"""
Services métier SYGET intégrés dans INJS LMD :
- Calcul d'empreinte métier, publication / republication idempotente, dépublication
- Notification de pointage Présences QR (verrouillage, clôture, quarantaine)
- Outbox transactionnelle
"""

from __future__ import annotations

import hashlib
import json
from typing import Any, Dict, List, Optional

from django.db import transaction

from syget.models import (
    InstantaneAttendusSeance,
    SeancePublicationRegistry,
    SygetSeance,
    SyncOutboxEvent,
)


class SygetInteropError(Exception):
    def __init__(self, code: str, message: str, status: int = 409):
        super().__init__(message)
        self.code = code
        self.message = message
        self.status = status


def empreinte_seance(seance: SygetSeance) -> str:
    data = {
        "groupe_id": seance.groupe_id,
        "module_id": seance.module_id,
        "date": seance.date.isoformat() if seance.date else "",
        "heure_debut": seance.heure_debut.strftime("%H:%M") if seance.heure_debut else "",
        "heure_fin": seance.heure_fin.strftime("%H:%M") if seance.heure_fin else "",
        "duree_minutes": seance.duree_minutes,
        "site_nom": seance.site_nom or "",
        "batiment_nom": seance.batiment_nom or "",
        "salle_nom": seance.salle_nom or "",
        "formateur_nom": seance.formateur_nom or "",
        "formateur_prenom": seance.formateur_prenom or "",
        "formateur_numero": seance.formateur_numero or "",
    }
    return hashlib.sha256(
        json.dumps(data, sort_keys=True, ensure_ascii=False).encode("utf-8")
    ).hexdigest()


def construire_payload_seance(
    registre: SeancePublicationRegistry,
    event_type: Optional[str] = None,
) -> Dict[str, Any]:
    seance = registre.seance
    if seance is None:
        return dict(registre.snapshot_payload or {})

    ev_type = event_type or (
        SyncOutboxEvent.EventType.SEANCE_PUBLIEE
        if registre.version == 1
        else SyncOutboxEvent.EventType.SEANCE_MODIFIEE
    )
    groupe = seance.groupe
    formation = groupe.formation
    module = seance.module
    inst = registre.instantanes_attendus.first()

    return {
        "idempotency_key": f"syget:{registre.seance_uuid}:v{registre.version}:{ev_type}",
        "event_type": ev_type,
        "source": "SYGET-INJS",
        "schema_version": 1,
        "seance_uuid": str(registre.seance_uuid),
        "seance_syget_id": seance.pk,
        "version": registre.version,
        "statut": registre.statut,
        "etat_pointage": registre.etat_pointage,
        "contexte_academique": {
            "formation": {
                "syget_id": formation.pk,
                "intitule": formation.intitule,
                "type_formation": formation.type_formation.code,
                "vague": formation.vague,
            },
            "module": {
                "syget_id": module.pk,
                "titre": module.titre,
            },
        },
        "programmation": {
            "date": seance.date.isoformat(),
            "heure_debut": seance.heure_debut.strftime("%H:%M"),
            "heure_fin": seance.heure_fin.strftime("%H:%M"),
            "duree_minutes": seance.duree_minutes,
        },
        "enseignant": {
            "nom": seance.formateur_nom,
            "prenom": seance.formateur_prenom,
            "numero_badge": seance.formateur_numero,
            "email": seance.formateur_email,
        },
        "groupes": [
            {
                "syget_groupe_id": groupe.pk,
                "nom": groupe.nom,
                "type_groupe": groupe.type_groupe,
            }
        ],
        "salle": {
            "site_nom": seance.site_nom,
            "batiment_nom": seance.batiment_nom,
            "salle_nom": seance.salle_nom,
        },
        "attendus": {
            "effectif": inst.effectif if inst else 0,
            "endpoint": f"/api/interop/seances/{registre.seance_uuid}/etudiants-attendus/",
            "liste": [],
        },
        "annulation": {
            "annulee": registre.statut == SeancePublicationRegistry.Statut.ANNULEE,
            "motif": registre.motif_annulation,
        },
    }


def _enregistrer_outbox(
    registre: SeancePublicationRegistry,
    event_type: str,
    payload: Dict[str, Any],
) -> SyncOutboxEvent:
    idempotency_key = f"syget:{registre.seance_uuid}:v{registre.version}:{event_type}"
    event, _ = SyncOutboxEvent.objects.get_or_create(
        idempotency_key=idempotency_key,
        defaults={
            "registre": registre,
            "event_type": event_type,
            "seance_version": registre.version,
            "payload": payload,
            "statut_livraison": SyncOutboxEvent.StatutLivraison.PENDING,
        },
    )
    return event


@transaction.atomic
def publier_seance(seance: SygetSeance) -> tuple[SeancePublicationRegistry, bool]:
    emp = empreinte_seance(seance)
    reg = SeancePublicationRegistry.objects.select_for_update().filter(seance=seance).first()

    if reg is None:
        reg = SeancePublicationRegistry.objects.create(
            seance=seance,
            cle_logique=f"syget:groupe:{seance.groupe_id}:module:{seance.module_id}:seance:{seance.pk}",
            version=1,
            empreinte=emp,
            statut=SeancePublicationRegistry.Statut.PUBLIEE,
        )
        ev_type = SyncOutboxEvent.EventType.SEANCE_PUBLIEE
        changed = True
    else:
        if reg.verrouillee:
            raise SygetInteropError("SEANCE_VERROUILLEE", "La séance est verrouillée suite à un pointage.", 409)
        if reg.empreinte == emp and reg.statut in (
            SeancePublicationRegistry.Statut.PUBLIEE,
            SeancePublicationRegistry.Statut.MODIFIEE,
        ):
            return reg, False
        reg.version += 1
        reg.empreinte = emp
        reg.statut = SeancePublicationRegistry.Statut.MODIFIEE
        reg.save(update_fields=["version", "empreinte", "statut", "updated_at"])
        ev_type = SyncOutboxEvent.EventType.SEANCE_MODIFIEE
        changed = True

    InstantaneAttendusSeance.objects.update_or_create(
        registre=reg,
        version=reg.version,
        defaults={"effectif": 0, "liste": [], "base": "INJS_LMD"},
    )
    payload = construire_payload_seance(reg, event_type=ev_type)
    reg.snapshot_payload = payload
    reg.save(update_fields=["snapshot_payload", "updated_at"])
    _enregistrer_outbox(reg, ev_type, payload)
    return reg, changed


@transaction.atomic
def depublier_seance(registre: SeancePublicationRegistry, motif: str = "") -> SeancePublicationRegistry:
    reg = SeancePublicationRegistry.objects.select_for_update().get(pk=registre.pk)
    if reg.verrouillee:
        raise SygetInteropError("SEANCE_VERROUILLEE", "Impossible de dépublier une séance verrouillée.", 409)
    if reg.statut == SeancePublicationRegistry.Statut.DEPUBLIEE:
        return reg

    reg.version += 1
    reg.statut = SeancePublicationRegistry.Statut.DEPUBLIEE
    if motif:
        reg.motif_annulation = motif
    payload = construire_payload_seance(reg, event_type=SyncOutboxEvent.EventType.SEANCE_DEPUBLIEE)
    reg.snapshot_payload = payload
    reg.save(update_fields=["version", "statut", "motif_annulation", "snapshot_payload", "updated_at"])
    _enregistrer_outbox(reg, SyncOutboxEvent.EventType.SEANCE_DEPUBLIEE, payload)
    return reg


@transaction.atomic
def notifier_pointage(
    registre: SeancePublicationRegistry,
    etat_pointage: str,
    nb_pointages: int,
) -> Dict[str, Any]:
    valid_etats = {c[0] for c in SeancePublicationRegistry.EtatPointage.choices}
    if etat_pointage not in valid_etats:
        raise SygetInteropError("ETAT_INCOHERENT", f"État de pointage invalide : {etat_pointage}", 422)
    if not isinstance(nb_pointages, int) or nb_pointages < 0:
        raise SygetInteropError("VALIDATION_ERROR", "nb_pointages doit être un entier positif.", 400)

    reg = SeancePublicationRegistry.objects.select_for_update().get(pk=registre.pk)
    if reg.statut == SeancePublicationRegistry.Statut.DEPUBLIEE and etat_pointage != SeancePublicationRegistry.EtatPointage.AUCUN:
        reg.mise_en_quarantaine = True
        reg.save(update_fields=["mise_en_quarantaine", "updated_at"])
        raise SygetInteropError(
            "POINTAGE_EN_QUARANTAINE",
            "Pointage reçu sur une séance dépubliée : mise en quarantaine.",
            409,
        )

    reg.etat_pointage = etat_pointage
    reg.nb_pointages_signales = nb_pointages
    if etat_pointage in (
        SeancePublicationRegistry.EtatPointage.DEJA_POINTEE,
        SeancePublicationRegistry.EtatPointage.CLOTUREE,
    ):
        reg.verrouillee = True

    if etat_pointage == SeancePublicationRegistry.EtatPointage.CLOTUREE:
        reg.statut = SeancePublicationRegistry.Statut.CLOTUREE
        reg.version += 1
        payload = construire_payload_seance(reg, event_type=SyncOutboxEvent.EventType.SEANCE_CLOTUREE)
        reg.snapshot_payload = payload
        reg.save(
            update_fields=[
                "etat_pointage",
                "nb_pointages_signales",
                "verrouillee",
                "statut",
                "version",
                "snapshot_payload",
                "updated_at",
            ]
        )
        _enregistrer_outbox(reg, SyncOutboxEvent.EventType.SEANCE_CLOTUREE, payload)
    else:
        reg.save(update_fields=["etat_pointage", "nb_pointages_signales", "verrouillee", "updated_at"])

    return {
        "seance_uuid": str(reg.seance_uuid),
        "statut": reg.statut,
        "etat_pointage": reg.etat_pointage,
        "nb_pointages_signales": reg.nb_pointages_signales,
        "verrouillee": reg.verrouillee,
        "mise_en_quarantaine": reg.mise_en_quarantaine,
        "resume_enregistre": True,
    }
