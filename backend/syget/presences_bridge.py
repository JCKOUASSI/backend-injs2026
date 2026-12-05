"""
Pont d'intégration directe SYGET ↔ Présences QR au sein d'INJS LMD (`backend/`).

Permet au module `presences` :
- De lire les séances publiées SYGET (`lister_seances_publiees_pour_presences`),
- De notifier l'état de pointage (`synchroniser_pointage_depuis_presences`) afin de
  verrouiller ou clôturer la séance dans `SeancePublicationRegistry` et émettre
  les événements outbox correspondants.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from syget.models import SeancePublicationRegistry
from syget.services import construire_payload_seance, notifier_pointage


def lister_seances_publiees_pour_presences(date_iso: Optional[str] = None) -> List[Dict[str, Any]]:
    """Retourne les séances SYGET publiées (non dépubliées) consommables par Présences QR."""
    qs = SeancePublicationRegistry.objects.select_related(
        "seance", "seance__groupe", "seance__groupe__formation", "seance__module"
    ).exclude(statut=SeancePublicationRegistry.Statut.DEPUBLIEE)
    if date_iso:
        qs = qs.filter(seance__date=date_iso)
    return [construire_payload_seance(reg) for reg in qs[:500]]


def synchroniser_pointage_depuis_presences(
    seance_uuid: str,
    etat_pointage: str,
    nb_pointages: int,
) -> Dict[str, Any]:
    """Propage un état de pointage depuis `presences` vers `SeancePublicationRegistry`."""
    reg = SeancePublicationRegistry.objects.get(seance_uuid=seance_uuid)
    return notifier_pointage(reg, etat_pointage=etat_pointage, nb_pointages=nb_pointages)
