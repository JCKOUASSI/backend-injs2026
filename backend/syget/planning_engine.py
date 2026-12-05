"""
Moteur de planification et détection de conflits SYGET (`backend/syget`).

Fournit :
- Détection des chevauchements horaires (groupe, salle, formateur) sur une date.
- Génération automatique de séances sans conflit sur une plage de jours ouvrés
  avec mode simulation (`dry_run=True`).
"""

from __future__ import annotations

import datetime
from typing import Any, Dict, List, Optional, Sequence

from django.db import transaction

from syget.models import SygetGroupe, SygetModule, SygetSeance


def _duree_minutes(heure_debut: datetime.time, heure_fin: datetime.time) -> int:
    dt_start = datetime.datetime.combine(datetime.date.today(), heure_debut)
    dt_end = datetime.datetime.combine(datetime.date.today(), heure_fin)
    delta = int((dt_end - dt_start).total_seconds() // 60)
    return max(delta, 1)


def detecter_conflits_creneau(
    *,
    groupe_id: int,
    date: datetime.date,
    heure_debut: datetime.time,
    heure_fin: datetime.time,
    salle_nom: str = "",
    formateur_nom: str = "",
    formateur_prenom: str = "",
    exclude_seance_id: Optional[int] = None,
) -> List[Dict[str, Any]]:
    """Retourne la liste des conflits (groupe, salle, formateur) sur un créneau donné."""
    qs = SygetSeance.objects.filter(
        date=date,
        heure_debut__lt=heure_fin,
        heure_fin__gt=heure_debut,
    ).select_related("groupe", "module")
    if exclude_seance_id is not None:
        qs = qs.exclude(pk=exclude_seance_id)

    salle_norm = (salle_nom or "").strip().lower()
    formateur_norm = f"{(formateur_nom or '').strip()} {(formateur_prenom or '').strip()}".strip().lower()

    conflits: List[Dict[str, Any]] = []
    for existing in qs:
        if existing.groupe_id == groupe_id:
            conflits.append(
                {
                    "type": "CONFLIT_GROUPE",
                    "seance_id": existing.pk,
                    "detail": f"Le groupe {existing.groupe.nom} a déjà {existing.module.titre} de {existing.heure_debut:%H:%M} à {existing.heure_fin:%H:%M}.",
                }
            )
        if salle_norm and (existing.salle_nom or "").strip().lower() == salle_norm:
            conflits.append(
                {
                    "type": "CONFLIT_SALLE",
                    "seance_id": existing.pk,
                    "detail": f"La salle {existing.salle_nom} est occupée par {existing.groupe.nom} de {existing.heure_debut:%H:%M} à {existing.heure_fin:%H:%M}.",
                }
            )
        existing_formateur = f"{(existing.formateur_nom or '').strip()} {(existing.formateur_prenom or '').strip()}".strip().lower()
        if formateur_norm and existing_formateur == formateur_norm:
            conflits.append(
                {
                    "type": "CONFLIT_FORMATEUR",
                    "seance_id": existing.pk,
                    "detail": f"Le formateur {existing.formateur_nom} {existing.formateur_prenom} intervient déjà sur {existing.groupe.nom}.",
                }
            )
    return conflits


def auditer_tous_les_conflits() -> List[Dict[str, Any]]:
    """Scanne toutes les séances SYGET et retourne les paires en conflit."""
    seances = list(SygetSeance.objects.select_related("groupe", "module").order_by("date", "heure_debut", "id"))
    conflits: List[Dict[str, Any]] = []
    seen_pairs = set()

    for idx, s1 in enumerate(seances):
        for s2 in seances[idx + 1 :]:
            if s2.date != s1.date:
                break
            if s2.heure_debut >= s1.heure_fin:
                continue
            pair_key = (s1.pk, s2.pk)
            if pair_key in seen_pairs:
                continue

            reasons = []
            if s1.groupe_id == s2.groupe_id:
                reasons.append("CONFLIT_GROUPE")
            if s1.salle_nom and s2.salle_nom and s1.salle_nom.strip().lower() == s2.salle_nom.strip().lower():
                reasons.append("CONFLIT_SALLE")
            f1 = f"{s1.formateur_nom} {s1.formateur_prenom}".strip().lower()
            f2 = f"{s2.formateur_nom} {s2.formateur_prenom}".strip().lower()
            if f1 and f1 == f2:
                reasons.append("CONFLIT_FORMATEUR")

            if reasons:
                seen_pairs.add(pair_key)
                conflits.append(
                    {
                        "date": s1.date.isoformat(),
                        "types": reasons,
                        "seance_1_id": s1.pk,
                        "seance_2_id": s2.pk,
                        "groupe_1": s1.groupe.nom,
                        "groupe_2": s2.groupe.nom,
                        "salle": s1.salle_nom,
                    }
                )
    return conflits


@transaction.atomic
def generer_planning_groupe(
    *,
    groupe: SygetGroupe,
    module: SygetModule,
    date_debut: datetime.date,
    nb_seances: int,
    heure_debut: datetime.time,
    heure_fin: datetime.time,
    jours_semaine: Sequence[int] = (0, 1, 2, 3, 4),
    site_nom: str = "INJS Marcory",
    batiment_nom: str = "Bloc A",
    salle_nom: str = "",
    formateur_nom: str = "",
    formateur_prenom: str = "",
    dry_run: bool = False,
) -> Dict[str, Any]:
    """
    Génère `nb_seances` séances sans conflit pour un groupe à partir de `date_debut`.
    En mode `dry_run=True`, simule le planning sans écrire en base.
    """
    duree = _duree_minutes(heure_debut, heure_fin)
    allowed_days = set(jours_semaine) or {0, 1, 2, 3, 4}
    planned: List[Dict[str, Any]] = []
    skipped_conflicts: List[Dict[str, Any]] = []

    current_date = date_debut
    max_horizon = max(nb_seances * 14, 90)
    steps = 0

    while len(planned) < nb_seances and steps < max_horizon:
        steps += 1
        if current_date.weekday() in allowed_days:
            conflits = detecter_conflits_creneau(
                groupe_id=groupe.pk,
                date=current_date,
                heure_debut=heure_debut,
                heure_fin=heure_fin,
                salle_nom=salle_nom,
                formateur_nom=formateur_nom,
                formateur_prenom=formateur_prenom,
            )
            if conflits:
                skipped_conflicts.append({"date": current_date.isoformat(), "conflits": conflits})
            else:
                if dry_run:
                    planned.append(
                        {
                            "id": None,
                            "date": current_date.isoformat(),
                            "heure_debut": heure_debut.strftime("%H:%M"),
                            "heure_fin": heure_fin.strftime("%H:%M"),
                            "duree_minutes": duree,
                            "salle_nom": salle_nom,
                        }
                    )
                else:
                    seance = SygetSeance.objects.create(
                        groupe=groupe,
                        module=module,
                        site_nom=site_nom,
                        batiment_nom=batiment_nom,
                        salle_nom=salle_nom,
                        formateur_nom=formateur_nom,
                        formateur_prenom=formateur_prenom,
                        date=current_date,
                        heure_debut=heure_debut,
                        heure_fin=heure_fin,
                        duree_minutes=duree,
                    )
                    planned.append(
                        {
                            "id": seance.pk,
                            "date": seance.date.isoformat(),
                            "heure_debut": seance.heure_debut.strftime("%H:%M"),
                            "heure_fin": seance.heure_fin.strftime("%H:%M"),
                            "duree_minutes": seance.duree_minutes,
                            "salle_nom": seance.salle_nom,
                        }
                    )
        current_date += datetime.timedelta(days=1)

    return {
        "dry_run": dry_run,
        "groupe_id": groupe.pk,
        "module_id": module.pk,
        "nb_demandees": nb_seances,
        "nb_planifiees": len(planned),
        "nb_conflits_evites": len(skipped_conflicts),
        "seances": planned,
        "conflits_evites": skipped_conflicts,
    }
