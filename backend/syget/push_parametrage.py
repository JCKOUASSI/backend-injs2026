"""Remplissage du Paramétrage SYGET depuis le Tableau de bord Référentiels INJS LMD.

Sens du flux : INJS LMD (source des référentiels) → SYGET (consommateur). Les
huit liaisons du contrat ``docs/liaisons-referentiels-syget.md`` sont lues dans
le registre du Tableau de bord (``referentiels.registre.REGISTRE``, clé
``liaison_syget``) : c'est donc le module « Tableau de bord » du hub
« Référentiels » qui déclare ce qui alimente chaque section du « Paramétrage »
du hub SYGET.

L'écriture distante est idempotente et non destructive (voir
``epdtinjs/apps/injs_lmd/services/sync_parametrage.py``) : SYGET crée ou met à
jour les valeurs, ne supprime et ne désactive jamais rien, et trace la
provenance de chaque valeur dans ``ExternalEntityMapping``.
"""

from __future__ import annotations

import json
import logging
from typing import Any, Callable, Dict, List, Optional

from django.utils import timezone

from referentiels.registre import REGISTRE
from syget.inbound import (
    CHEMIN_SESSION,
    _cible_syget,
    _cookies_depuis_entetes,
    _en_tete_cookie,
    _transport_sortant,
)

logger = logging.getLogger(__name__)

CHEMIN_PARAMETRAGE_REFERENTIELS = "/api/interop/parametrage/referentiels/"

TransportCallable = Callable[[str, str, Dict[str, str], Optional[bytes]], Any]

# Slugs du registre servis par ce module, dans l'ordre des sections du Paramétrage.
SLUGS_LIES: tuple[str, ...] = tuple(
    slug for slug, entree in REGISTRE.items() if isinstance(entree, dict) and entree.get("liaison_syget")
)


def _date(valeur: Any) -> str:
    return valeur.isoformat() if valeur else ""


def _lignes_types_formation() -> List[Dict[str, Any]]:
    from scolarite.models import TypeFormation

    return [
        {"id": objet.pk, "code": objet.code, "libelle": objet.libelle}
        for objet in TypeFormation.objects.filter(actif=True).order_by("code")
    ]


def _lignes_modules() -> List[Dict[str, Any]]:
    from referentiels.models import RefModuleOfficiel

    return [
        {
            "id": objet.pk,
            "intitule": objet.libelle,
            "filiere_code": objet.filiere_code,
            "semestre": objet.semestre,
            # La spécialité SYGET (affectation des enseignants) n'est pas portée
            # par le référentiel : les modules créés rejoignent la spécialité
            # générale existante ; les modules déjà configurés ne sont pas touchés.
            "specialite_code": "GENERAL",
            "specialite_libelle": "Général / non classé",
        }
        for objet in RefModuleOfficiel.objects.filter(actif=True, archive=False).order_by("pk")
    ]


def _lignes_niveaux() -> List[Dict[str, Any]]:
    from scolarite.models import Niveau

    return [
        {
            "id": objet.pk,
            "code": objet.code,
            "libelle": objet.libelle,
            "cycle": objet.cycle,
            "ordre": objet.ordre,
            "credits": objet.credits_requis,
        }
        for objet in Niveau.objects.filter(actif=True).order_by("ordre", "code")
    ]


def _lignes_semestres() -> List[Dict[str, Any]]:
    from scolarite.models import Semestre

    lignes = []
    for objet in Semestre.objects.filter(actif=True).select_related("niveau").order_by("numero"):
        code = (objet.libelle or "").strip() or f"S{objet.numero}"
        lignes.append(
            {
                "id": objet.pk,
                "numero": objet.numero,
                "code": code,
                "libelle": code if code.upper() != f"S{objet.numero}".upper() else f"Semestre {objet.numero}",
                "niveau_code": objet.niveau.code if objet.niveau_id else "",
            }
        )
    return lignes


def _lignes_volumes() -> List[Dict[str, Any]]:
    from referentiels.models import RefVolumeHoraireFormation

    lignes = []
    for objet in (
        RefVolumeHoraireFormation.objects.filter(actif=True, archive=False)
        .select_related("formation")
        .order_by("formation__intitule", "intitule_module")
    ):
        lignes.append(
            {
                "id": objet.pk,
                "module": objet.intitule_module,
                "formation": objet.formation.intitule if objet.formation_id else "",
                "heures_cm": float(objet.heures_cm or 0),
                "heures_td": float(objet.heures_td or 0),
                "heures_tp": float(objet.heures_tp or 0),
                "heures_stage": float(objet.heures_stage or 0),
                "heures_total": float(objet.heures_total or 0),
                "source_document": objet.source_document,
            }
        )
    return lignes


def _lignes_vagues() -> List[Dict[str, Any]]:
    from formations.models import RefVague

    return [
        {
            "id": objet.pk,
            "code": objet.code,
            "libelle": objet.libelle,
            "ordre": objet.ordre,
            "periode_debut": _date(objet.periode_debut),
            "periode_fin": _date(objet.periode_fin),
            "effectif_prevu": objet.effectif_prevu,
            "effectif_reel": objet.effectif_reel,
        }
        for objet in RefVague.objects.filter(actif=True).order_by("ordre", "code")
    ]


def _lignes_batiments() -> List[Dict[str, Any]]:
    from formations.models import RefBatiment

    return [
        {
            "id": objet.pk,
            "nom": objet.nom,
            "site": objet.site.nom if objet.site_id else "",
            "site_id": objet.site_id or "",
        }
        for objet in RefBatiment.objects.filter(actif=True).select_related("site").order_by("site__nom", "nom")
    ]


def _lignes_salles() -> List[Dict[str, Any]]:
    from formations.models import RefSalle

    return [
        {
            "id": objet.pk,
            "code": objet.code,
            "nom": objet.nom,
            "batiment": objet.batiment.nom if objet.batiment_id else "",
            "site": objet.site.nom if objet.site_id else "",
            "capacite": objet.capacite,
            "type_lieu": objet.type_lieu,
        }
        for objet in RefSalle.objects.filter(actif=True).select_related("batiment", "site").order_by("nom")
    ]


_COLLECTEURS: Dict[str, Callable[[], List[Dict[str, Any]]]] = {
    "types-formation": _lignes_types_formation,
    "modules-officiels": _lignes_modules,
    "niveaux": _lignes_niveaux,
    "semestres": _lignes_semestres,
    "volumes-modules": _lignes_volumes,
    "vagues": _lignes_vagues,
    "batiments": _lignes_batiments,
    "salles": _lignes_salles,
}


def collecter_payload_parametrage(slugs: Optional[List[str]] = None) -> Dict[str, Any]:
    """Construit le payload des liaisons depuis les référentiels INJS LMD."""
    cibles = [slug for slug in (slugs or SLUGS_LIES) if slug in _COLLECTEURS]
    liaisons: Dict[str, Any] = {}
    for slug in cibles:
        entree = REGISTRE[slug]
        liaison = entree.get("liaison_syget") or {}
        items = _COLLECTEURS[slug]()
        liaisons[slug] = {
            "section": liaison.get("section", entree.get("libelle", slug)),
            "ancre": liaison.get("ancre", slug),
            "libelle_referentiel": entree.get("libelle", slug),
            "items": items,
        }
    return {
        "source": "Tableau de bord — Référentiels INJS LMD",
        "pousse_le": timezone.now().isoformat(),
        "liaisons": liaisons,
    }


def etat_liaisons_parametrage(
    *,
    base_url: Optional[str] = None,
    utilisateur: Optional[str] = None,
    transport: Optional[TransportCallable] = None,
) -> Dict[str, Any]:
    """Lit l'état courant des huit liaisons côté SYGET (effectifs et provenance)."""
    base, compte = _cible_syget(base_url, utilisateur)
    envoyer = transport or _transport_sortant
    url = f"{base}{CHEMIN_PARAMETRAGE_REFERENTIELS}"
    entetes = {"Accept": "application/json", "X-INJS-LMD-USER": compte}
    try:
        statut, _, corps = envoyer("GET", url, entetes, None)
    except Exception as exc:  # noqa: BLE001 — SYGET peut être arrêté
        logger.warning("SYGET : état du Paramétrage indisponible (%s)", type(exc).__name__)
        return {"ok": False, "detail": f"SYGET injoignable ({type(exc).__name__})."}
    if statut != 200:
        return {"ok": False, "detail": f"SYGET a répondu HTTP {statut}.", "statut_http": statut}
    try:
        retour = json.loads(corps.decode("utf-8")) if isinstance(corps, bytes) else json.loads(corps or "{}")
    except ValueError:
        return {"ok": False, "detail": "Réponse SYGET illisible."}
    return {"ok": True, **retour}


def pousser_parametrage_vers_syget(
    *,
    slugs: Optional[List[str]] = None,
    base_url: Optional[str] = None,
    utilisateur: Optional[str] = None,
    transport: Optional[TransportCallable] = None,
) -> Dict[str, Any]:
    """Pousse les référentiels du Tableau de bord vers le Paramétrage SYGET.

    Best-effort : aucune exception ne remonte, le résultat porte ``ok`` et le
    bilan par section renvoyé par SYGET.
    """
    payload = collecter_payload_parametrage(slugs)
    recues = {slug: len(liaison["items"]) for slug, liaison in payload["liaisons"].items()}
    base, compte = _cible_syget(base_url, utilisateur)
    envoyer = transport or _transport_sortant
    url = f"{base}{CHEMIN_PARAMETRAGE_REFERENTIELS}"

    # Écriture protégée par CSRF côté SYGET : on ouvre d'abord une session SSO
    # (même mécanique que `notifier_pointage_vers_syget`).
    cookies: Dict[str, str] = {}
    try:
        _, entetes_session, _ = envoyer("GET", f"{base}{CHEMIN_SESSION}", {"X-INJS-LMD-USER": compte}, None)
        cookies = _cookies_depuis_entetes(entetes_session)
    except Exception:  # noqa: BLE001 — le jeton de service peut suffire
        logger.debug("SYGET : session CSRF indisponible pour le remplissage du Paramétrage", exc_info=True)

    entetes = {
        "Content-Type": "application/json",
        "Accept": "application/json",
        "X-INJS-LMD-USER": compte,
        "Origin": base,
        "Referer": url,
    }
    if cookies:
        entetes["Cookie"] = _en_tete_cookie(cookies)
    if cookies.get("csrftoken"):
        entetes["X-CSRFToken"] = cookies["csrftoken"]

    corps = json.dumps(payload, ensure_ascii=False, default=str).encode("utf-8")
    try:
        statut, _, reponse = envoyer("POST", url, entetes, corps)
    except Exception as exc:  # noqa: BLE001 — SYGET peut être arrêté
        logger.warning("SYGET : remplissage du Paramétrage impossible (%s)", type(exc).__name__)
        return {
            "ok": False,
            "detail": f"SYGET injoignable ({type(exc).__name__}).",
            "valeurs_collectees": recues,
        }

    try:
        retour = json.loads(reponse.decode("utf-8")) if isinstance(reponse, bytes) else json.loads(reponse or "{}")
    except ValueError:
        retour = {}
    if not 200 <= statut < 300:
        return {
            "ok": False,
            "statut_http": statut,
            "detail": (retour or {}).get("detail") or f"SYGET a refusé le remplissage (HTTP {statut}).",
            "valeurs_collectees": recues,
        }
    retour.setdefault("ok", True)
    retour["valeurs_collectees"] = recues
    logger.info(
        "Paramétrage SYGET rempli depuis les référentiels : %s",
        retour.get("synthese"),
    )
    return retour
