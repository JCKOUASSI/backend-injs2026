"""
Synchronisation interne idempotente des référentiels INJS LMD → SYGET (`backend/syget`).

Lit `formations.RefFormation` et `referentiels.RefModuleOfficiel` sans aucune
modification destructive, crée/met à jour `SygetTypeFormation`, `SygetSpecialite`,
`SygetFormation`, `SygetModule` et enregistre chaque lien dans `ExternalEntityMapping`.
"""

from __future__ import annotations

from typing import Dict

from django.db import transaction

from formations.models import RefFormation
from referentiels.models import RefModuleOfficiel
from syget.models import (
    ExternalEntityMapping,
    SygetFormation,
    SygetModule,
    SygetSpecialite,
    SygetTypeFormation,
)


def _upsert_mapping(entity_type: str, syget_id: int, injs_id: int, code: str = "") -> None:
    syget_str = str(syget_id)
    injs_str = str(injs_id)
    existing = ExternalEntityMapping.objects.filter(
        source_system=ExternalEntityMapping.SourceSystem.INJS_LMD,
        entity_type=entity_type,
        syget_id=syget_str,
    ).first()
    if existing:
        if existing.injs_id != injs_str:
            ids = list(existing.metadata.get("injs_ids", []))
            if injs_str not in ids:
                ids.append(injs_str)
                existing.metadata["injs_ids"] = ids
                existing.save(update_fields=["metadata", "updated_at"])
        return
    ExternalEntityMapping.objects.update_or_create(
        source_system=ExternalEntityMapping.SourceSystem.INJS_LMD,
        entity_type=entity_type,
        injs_id=injs_str,
        defaults={
            "syget_id": syget_str,
            "external_code": (code or "")[:120],
        },
    )


@transaction.atomic
def synchroniser_referentiels_injs_vers_syget() -> Dict[str, Dict[str, int]]:
    """Synchronise formations et modules officiels INJS LMD vers les tables SYGET."""
    default_type, _ = SygetTypeFormation.objects.get_or_create(
        code="LMD",
        defaults={"libelle": "Formation LMD INJS"},
    )
    default_spec, _ = SygetSpecialite.objects.get_or_create(
        code="INJS",
        defaults={"libelle": "Référentiel officiel INJS"},
    )

    f_created = f_updated = f_skipped = 0
    for rf in RefFormation.objects.filter(actif=True, archive=False).order_by("id"):
        type_code = (rf.type_diplome or "LMD").strip().upper()[:20] or "LMD"
        type_f, _ = SygetTypeFormation.objects.get_or_create(
            code=type_code,
            defaults={"libelle": rf.type_diplome or "Formation LMD INJS"},
        )
        mapping = ExternalEntityMapping.objects.filter(
            source_system=ExternalEntityMapping.SourceSystem.INJS_LMD,
            entity_type=ExternalEntityMapping.EntityType.FORMATION,
            injs_id=str(rf.pk),
        ).first()

        syget_f = None
        if mapping:
            syget_f = SygetFormation.objects.filter(pk=int(mapping.syget_id)).first()
        if syget_f is None:
            syget_f = SygetFormation.objects.filter(intitule__iexact=rf.intitule).first()

        if syget_f is None:
            syget_f = SygetFormation.objects.create(
                intitule=rf.intitule[:200],
                type_formation=type_f or default_type,
                vague=(rf.filiere_code or "")[:50],
            )
            f_created += 1
        else:
            changed = []
            if syget_f.intitule != rf.intitule[:200]:
                syget_f.intitule = rf.intitule[:200]
                changed.append("intitule")
            if syget_f.type_formation_id != type_f.pk:
                syget_f.type_formation = type_f
                changed.append("type_formation")
            if changed:
                syget_f.save(update_fields=changed)
                f_updated += 1
            else:
                f_skipped += 1

        _upsert_mapping(
            ExternalEntityMapping.EntityType.FORMATION,
            syget_id=syget_f.pk,
            injs_id=rf.pk,
            code=rf.code or rf.filiere_code or "",
        )

    m_created = m_updated = m_skipped = 0
    for rm in RefModuleOfficiel.objects.filter(actif=True, archive=False).order_by("id"):
        titre = (rm.libelle or "").strip()[:200]
        if not titre:
            m_skipped += 1
            continue
        spec_code = (rm.filiere_code or "INJS").strip().upper()[:50] or "INJS"
        spec, _ = SygetSpecialite.objects.get_or_create(
            code=spec_code,
            defaults={"libelle": f"Filière {spec_code}"},
        )
        mod = SygetModule.objects.filter(titre__iexact=titre).first()
        if mod is None:
            mod = SygetModule.objects.create(
                titre=titre,
                specialite=spec or default_spec,
                actif=True,
            )
            m_created += 1
        else:
            if mod.specialite_id != spec.pk:
                mod.specialite = spec
                mod.save(update_fields=["specialite"])
                m_updated += 1
            else:
                m_skipped += 1

        _upsert_mapping(
            ExternalEntityMapping.EntityType.MODULE,
            syget_id=mod.pk,
            injs_id=rm.pk,
            code=spec_code,
        )

    return {
        "formations": {"created": f_created, "updated": f_updated, "skipped": f_skipped},
        "modules": {"created": m_created, "updated": m_updated, "skipped": m_skipped},
    }
