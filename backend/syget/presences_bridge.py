"""
Pont d'intégration directe SYGET ↔ Présences QR au sein d'INJS LMD (`backend/`).

Permet au module `presences` :
- De lire les séances publiées SYGET (`lister_seances_publiees_pour_presences`),
- De notifier l'état de pointage (`synchroniser_pointage_depuis_presences`) afin de
  verrouiller ou clôturer la séance dans `SeancePublicationRegistry` et émettre
  les événements outbox correspondants.

La notification depuis une séance EDT miroir SYGET
(`notifier_pointage_depuis_affectation`) est **best-effort** : si l'affectation
n'est pas rattachée à un registre SYGET, elle ne fait rien et ne doit jamais
faire échouer le badgeage Présences QR.
"""

from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional

from django.core.exceptions import ValidationError

from syget.models import SeancePublicationRegistry
from syget.services import construire_payload_seance, notifier_pointage

logger = logging.getLogger(__name__)


def lister_seances_publiees_pour_presences(date_iso: Optional[str] = None) -> List[Dict[str, Any]]:
    """Retourne les séances SYGET publiées (non dépubliées) consommables par Présences QR.

    Deux provenances, sans doublon :
    - le registre local (séances SYGET gérées dans INJS LMD) ;
    - le sens retour SYGET → INJS LMD (séances publiées dans epdtinjs, reçues
      par webhook signé ou par le flux pull — voir `syget.inbound`).
    """
    qs = SeancePublicationRegistry.objects.select_related(
        "seance", "seance__groupe", "seance__groupe__formation", "seance__module"
    ).exclude(statut=SeancePublicationRegistry.Statut.DEPUBLIEE)
    if date_iso:
        qs = qs.filter(seance__date=date_iso)
    seances = [construire_payload_seance(reg) for reg in qs[:500]]

    from syget.inbound import lister_seances_syget_distantes

    vus = {str(s.get("seance_uuid")) for s in seances if s.get("seance_uuid")}
    for distante in lister_seances_syget_distantes(date_iso):
        if str(distante.get("seance_uuid")) in vus:
            continue
        seances.append(distante)
    return seances[:500]


def synchroniser_pointage_depuis_presences(
    seance_uuid: str,
    etat_pointage: str,
    nb_pointages: int,
) -> Dict[str, Any]:
    """Propage un état de pointage depuis `presences` vers `SeancePublicationRegistry`."""
    reg = SeancePublicationRegistry.objects.get(seance_uuid=seance_uuid)
    return notifier_pointage(reg, etat_pointage=etat_pointage, nb_pointages=nb_pointages)


def registre_pour_affectation(affectation) -> Optional[SeancePublicationRegistry]:
    """Retrouve le registre SYGET d'une affectation EDT miroir SYGET, si elle en a un.

    Correspondances tentées (dans l'ordre) : ``cle_logique`` égale à
    ``cle_occurrence_v2``, puis ``seance_uuid`` égal au suffixe d'une clé
    ``SYGET-<uuid>``. Toute autre affectation (voie legacy) renvoie ``None``.
    """
    cle = (getattr(affectation, "cle_occurrence_v2", "") or "").strip()
    if not cle:
        return None
    reg = SeancePublicationRegistry.objects.filter(cle_logique=cle).first()
    if reg is not None:
        return reg
    if cle.startswith("SYGET-"):
        reg = SeancePublicationRegistry.objects.filter(
            seance_uuid=cle[len("SYGET-"):].strip()
        ).first()
        if reg is not None:
            return reg
    return None


def seance_syget_distante_depuis_affectation(affectation) -> Optional[str]:
    """UUID d'une séance SYGET (epdtinjs) connue par le sens retour, si elle correspond.

    Une affectation EDT miroir porte ``cle_occurrence_v2`` = ``SYGET-<uuid>``
    (ou une ``cle_logique`` du registre). Quand la séance vient de l'application
    SYGET distante — et non du registre local — c'est cette dernière qu'il faut
    prévenir du pointage.
    """
    from syget.models import SygetInboundEvent

    cle = (getattr(affectation, "cle_occurrence_v2", "") or "").strip()
    if not cle:
        return None
    candidats = []
    if cle.upper().startswith("SYGET-"):
        candidats.append(cle[len("SYGET-"):].strip())
    candidats.append(cle)
    for candidat in candidats:
        try:
            if SygetInboundEvent.objects.filter(seance_uuid=candidat).exists():
                return str(candidat)
        except (TypeError, ValueError, ValidationError):
            continue  # clé non UUID : ce n'est pas une séance SYGET distante
    return None


def notifier_pointage_depuis_affectation(
    affectation,
    etat_pointage: str,
    nb_pointages: int,
) -> Optional[Dict[str, Any]]:
    """Notifie SYGET d'un pointage Présences QR sur une séance miroir SYGET.

    Deux destinataires possibles, non exclusifs :
    - le registre local ``SeancePublicationRegistry`` (séances SYGET gérées dans
      INJS LMD) ;
    - l'application SYGET distante (epdtinjs) quand la séance vient du sens
      retour : ``POST /api/interop/seances/<uuid>/notifier-pointage/``.

    Best-effort : renvoie ``None`` (sans erreur) quand l'affectation n'est pas
    rattachée à SYGET ou quand la notification échoue — le badgeage Présences
    QR ne doit jamais être bloqué par le pont SYGET.
    """
    resultat: Optional[Dict[str, Any]] = None
    try:
        reg = registre_pour_affectation(affectation)
        if reg is not None:
            resultat = notifier_pointage(
                reg, etat_pointage=etat_pointage, nb_pointages=nb_pointages
            )
    except Exception:  # noqa: BLE001 — pont best-effort, jamais bloquant
        logger.warning(
            "Pont SYGET↔Présences : notification locale ignorée pour l'affectation %s",
            getattr(affectation, "pk", "?"),
            exc_info=True,
        )

    try:
        uuid_distant = seance_syget_distante_depuis_affectation(affectation)
        if uuid_distant:
            from syget.inbound import notifier_pointage_vers_syget

            distant = notifier_pointage_vers_syget(uuid_distant, etat_pointage, nb_pointages)
            if resultat is None:
                resultat = distant
            else:
                resultat = dict(resultat, notification_syget_distante=distant)
    except Exception:  # noqa: BLE001 — pont best-effort, jamais bloquant
        logger.warning(
            "Pont SYGET↔Présences : notification distante ignorée pour l'affectation %s",
            getattr(affectation, "pk", "?"),
            exc_info=True,
        )
    return resultat
