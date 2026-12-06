"""Remplissage du Paramétrage SYGET depuis le Tableau de bord Référentiels INJS LMD.

Contrat : `docs/liaisons-referentiels-syget.md`. Les huit liaisons déclarées dans
le registre INJS LMD (`backend/referentiels/registre.py`, clé `liaison_syget`)
sont la seule source des données affichées par le module « Paramétrage » :

===========================  ==========================================  ======================
Liaison (slug registre)      Cible SYGET                                 Section Paramétrage
===========================  ==========================================  ======================
`types-formation`            `referentiels.TypeFormation`                Types de formation
`modules-officiels`          `referentiels.Module` (+ `Specialite`)      Modules
`niveaux`                    `injs_lmd.NiveauRef`                        Niveaux académiques
`semestres`                  `injs_lmd.SemestreRef`                      Semestres
`volumes-modules`            `injs_lmd.VolumeHoraireModuleRef`           Volume
`vagues`                     `parametrage.Vague`                         Vagues
`batiments`                  `parametrage.Batiment` (+ `Site`)           Lieux pédagogiques
`salles`                     `parametrage.Salle`                         Lieux pédagogiques
===========================  ==========================================  ======================

Règles, conformément aux exigences d'intégration (additif et réversible) :

* aucune suppression, aucune désactivation : une valeur locale absente du
  référentiel est conservée telle quelle ;
* les champs non sourcés (ex. `actif` d'une valeur existante, règles
  d'association module/type) ne sont jamais réécrits ;
* chaque valeur écrite est tracée dans `ExternalEntityMapping`
  (`source_system=INJS_LMD`, `metadata.liaison`), ce qui permet de distinguer
  une valeur venue du référentiel d'une valeur créée localement ;
* l'opération est idempotente : rejouer le même payload ne crée rien.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Any

from django.core.exceptions import ValidationError
from django.db import transaction

from apps.injs_lmd.models import (
    CycleLMDChoices,
    ExternalEntityMapping,
    NiveauRef,
    SemestreRef,
    VolumeHoraireModuleRef,
)
from apps.parametrage.models import Batiment, Salle, Site, Vague
from apps.referentiels.models import Module, Specialite, TypeFormation

logger = logging.getLogger("apps.injs_lmd")

SOURCE_LIBELLE = "Tableau de bord — Référentiels INJS LMD"

# Miroir déclaratif du registre INJS LMD : l'ordre suit celui du Paramétrage.
LIAISONS_PARAMETRAGE: tuple[dict[str, str], ...] = (
    {"slug": "types-formation", "section": "Types de formation", "ancre": "types-formation"},
    {"slug": "modules-officiels", "section": "Modules", "ancre": "modules"},
    {"slug": "niveaux", "section": "Niveaux académiques", "ancre": "niveaux-academiques"},
    {"slug": "semestres", "section": "Semestres", "ancre": "semestres"},
    {"slug": "volumes-modules", "section": "Volume horaire", "ancre": "volumes"},
    {"slug": "vagues", "section": "Vagues", "ancre": "vagues"},
    {"slug": "batiments", "section": "Lieux pédagogiques", "ancre": "lieux-pedagogiques"},
    {"slug": "salles", "section": "Lieux pédagogiques", "ancre": "lieux-pedagogiques"},
)

_SECTIONS_PAR_SLUG = {liaison["slug"]: liaison for liaison in LIAISONS_PARAMETRAGE}


@dataclass
class _Compteur:
    """Bilan d'une section : écritures, valeurs déjà conformes, rejets motivés."""

    cree: int = 0
    mis_a_jour: int = 0
    inchanges: int = 0
    ignores: int = 0
    motifs: list[str] = field(default_factory=list)

    def ignorer(self, motif: str) -> None:
        self.ignores += 1
        if motif not in self.motifs and len(self.motifs) < 5:
            self.motifs.append(motif)

    def as_dict(self) -> dict[str, Any]:
        return {
            "cree": self.cree,
            "mis_a_jour": self.mis_a_jour,
            "inchanges": self.inchanges,
            "ignores": self.ignores,
            "motifs": list(self.motifs),
        }


def _texte(valeur: Any, limite: int) -> str:
    return str(valeur or "").strip()[:limite]


def _texte_strict(valeur: Any, limite: int, compteur: "_Compteur", quoi: str) -> str | None:
    """Texte borné sans troncature : une valeur trop longue est rejetée et motivée.

    Tronquer fusionnerait deux valeurs distinctes du référentiel (ex. deux
    salles homonymes après coupure) ; on préfère un rejet visible. Retourne
    ``None`` quand la valeur est rejetée (déjà décomptée dans ``compteur``).
    """
    texte = str(valeur or "").strip()
    if len(texte) > limite:
        compteur.ignorer(f"{quoi} trop long (> {limite} caractères)")
        return None
    return texte


def _entier(valeur: Any, defaut: int = 0, minimum: int = 0, maximum: int | None = None) -> int:
    try:
        nombre = int(round(float(valeur)))
    except (TypeError, ValueError):
        return defaut
    nombre = max(minimum, nombre)
    if maximum is not None:
        nombre = min(maximum, nombre)
    return nombre


def _tracer(
    entity_type: str,
    objet: Any,
    item: dict[str, Any],
    slug: str,
    code_metier: str = "",
    metadata: dict[str, Any] | None = None,
) -> None:
    """Trace la provenance « Référentiels INJS LMD » d'une valeur du Paramétrage.

    Une valeur SYGET peut correspondre à plusieurs valeurs du référentiel (ex.
    un même module officiel décliné par filière et par semestre) : la
    correspondance est unique par entité SYGET et les identifiants INJS
    supplémentaires sont accumulés dans ``metadata.injs_ids``.
    """
    externe = _texte(item.get("id"), 128) or _texte(code_metier, 128)
    if not externe:
        return
    nouvelles = {
        "liaison": slug,
        "section": _SECTIONS_PAR_SLUG[slug]["section"],
        "source": SOURCE_LIBELLE,
        **(metadata or {}),
    }
    existante = ExternalEntityMapping.objects.filter(
        entity_type=entity_type,
        source_system=ExternalEntityMapping.SourceSystem.INJS_LMD,
        syget_id=objet.pk,
    ).first()
    if existante is not None:
        identifiants = list((existante.metadata or {}).get("injs_ids") or [existante.external_id])
        if externe not in identifiants:
            identifiants.append(externe)
        nouvelles["injs_ids"] = identifiants[:50]
        existante.external_id = existante.external_id or externe
        existante.code_metier = existante.code_metier or _texte(code_metier, 255)
        existante.metadata = {**(existante.metadata or {}), **nouvelles}
        existante.save(update_fields=["external_id", "code_metier", "metadata", "synced_at"])
        return
    ExternalEntityMapping.objects.create(
        entity_type=entity_type,
        source_system=ExternalEntityMapping.SourceSystem.INJS_LMD,
        external_id=externe,
        syget_id=objet.pk,
        code_metier=_texte(code_metier, 255),
        metadata={**nouvelles, "injs_ids": [externe]},
    )


def _ecrire(objet: Any, valeurs: dict[str, Any], compteur: _Compteur) -> bool:
    """Applique les valeurs sourcées ; retourne True si l'objet a changé."""
    changes = {champ: valeur for champ, valeur in valeurs.items() if getattr(objet, champ) != valeur}
    if not changes:
        compteur.inchanges += 1
        return False
    for champ, valeur in changes.items():
        setattr(objet, champ, valeur)
    objet.save(update_fields=[*changes, "updated_at"] if hasattr(objet, "updated_at") else list(changes))
    compteur.mis_a_jour += 1
    return True


# --------------------------------------------------------------------------- #
# Sections
# --------------------------------------------------------------------------- #
def _sync_types_formation(items: list[dict[str, Any]]) -> _Compteur:
    compteur = _Compteur()
    for item in items:
        code_brut = _texte_strict(item.get("code"), 20, compteur, "code de type")
        libelle = _texte_strict(item.get("libelle"), 100, compteur, "libellé de type")
        if code_brut is None or libelle is None:
            continue
        code = code_brut.upper()
        if not code or not libelle:
            compteur.ignorer("code ou libellé absent")
            continue
        objet = TypeFormation.objects.filter(code__iexact=code).first()
        if objet is None:
            try:
                objet = TypeFormation.objects.create(code=code, libelle=libelle)
            except ValidationError as exc:
                compteur.ignorer(f"type refusé ({exc.messages[0] if exc.messages else 'validation'})")
                continue
            compteur.cree += 1
        else:
            _ecrire(objet, {"libelle": libelle}, compteur)
        _tracer(ExternalEntityMapping.EntityType.TYPE_FORMATION, objet, item, "types-formation", code)
    return compteur


def _resoudre_specialite(item: dict[str, Any]) -> Specialite | None:
    code = _texte(item.get("specialite_code"), 50).upper()
    libelle = _texte(item.get("specialite_libelle"), 200) or code
    if not code:
        return None
    objet = Specialite.objects.filter(code__iexact=code).first()
    if objet is None and libelle:
        objet = Specialite.objects.filter(libelle__iexact=libelle).first()
    if objet is None:
        try:
            objet = Specialite.objects.create(code=code, libelle=libelle)
        except ValidationError:
            return None
    return objet


def _sync_modules(items: list[dict[str, Any]]) -> _Compteur:
    compteur = _Compteur()
    for item in items:
        titre = _texte_strict(
            item.get("intitule") or item.get("libelle") or item.get("titre"), 200, compteur, "intitulé de module"
        )
        if titre is None:
            continue
        if not titre:
            compteur.ignorer("intitulé absent")
            continue
        objet = Module.objects.filter(titre__iexact=titre).first()
        if objet is None:
            # La spécialité n'est pas portée par le référentiel INJS LMD : elle
            # n'est renseignée qu'à la création (affectation des enseignants),
            # jamais réécrite sur un module déjà configuré dans SYGET.
            specialite = _resoudre_specialite(item)
            if specialite is None:
                compteur.ignorer(f"module « {titre[:40]} » sans spécialité résoluble")
                continue
            try:
                objet = Module.objects.create(titre=titre, actif=True, specialite=specialite)
            except ValidationError as exc:
                compteur.ignorer(f"module refusé ({exc.messages[0] if exc.messages else 'validation'})")
                continue
            compteur.cree += 1
        else:
            compteur.inchanges += 1
        _tracer(
            ExternalEntityMapping.EntityType.MODULE,
            objet,
            item,
            "modules-officiels",
            titre,
            {"filiere_code": _texte(item.get("filiere_code"), 16), "semestre": item.get("semestre")},
        )
    return compteur


def _sync_niveaux(items: list[dict[str, Any]]) -> _Compteur:
    compteur = _Compteur()
    cycles = {choix.value for choix in CycleLMDChoices}
    for item in items:
        code_brut = _texte_strict(item.get("code"), 20, compteur, "code de niveau")
        libelle = _texte_strict(item.get("libelle"), 120, compteur, "libellé de niveau")
        if code_brut is None or libelle is None:
            continue
        code = code_brut.upper()
        if not code:
            compteur.ignorer("code de niveau absent")
            continue
        cycle = _texte(item.get("cycle"), 24).upper()
        if cycle not in cycles:
            cycle = CycleLMDChoices.LICENCE.value
        valeurs = {
            "libelle": libelle or code,
            "cycle": cycle,
            "ordre": _entier(item.get("ordre"), 1, minimum=1, maximum=99),
            "credits_annuels_ects": _entier(item.get("credits"), 60, minimum=0, maximum=600),
            "injs_external_id": _texte(item.get("id"), 64),
        }
        objet = NiveauRef.objects.filter(code__iexact=code).first()
        if objet is None:
            try:
                objet = NiveauRef.objects.create(code=code, **valeurs)
            except ValidationError as exc:
                compteur.ignorer(f"niveau refusé ({exc.messages[0] if exc.messages else 'validation'})")
                continue
            compteur.cree += 1
        else:
            _ecrire(objet, valeurs, compteur)
        _tracer(ExternalEntityMapping.EntityType.NIVEAU, objet, item, "niveaux", code)
    return compteur


def _sync_semestres(items: list[dict[str, Any]]) -> _Compteur:
    compteur = _Compteur()
    for item in items:
        numero = _entier(item.get("numero"), 0, minimum=1, maximum=16)
        if not numero:
            compteur.ignorer("numéro de semestre absent")
            continue
        code_brut = _texte_strict(item.get("code"), 12, compteur, "code de semestre")
        libelle_sem = _texte_strict(item.get("libelle"), 100, compteur, "libellé de semestre")
        if code_brut is None or libelle_sem is None:
            continue
        code = code_brut.upper() or f"S{numero}"
        niveau_code = _texte(item.get("niveau_code"), 20).upper()
        niveau = NiveauRef.objects.filter(code__iexact=niveau_code).first() if niveau_code else None
        if niveau is None:
            compteur.ignorer(f"semestre {code} : niveau « {niveau_code or '?'} » inconnu")
            continue
        valeurs = {
            "code": code,
            "libelle": libelle_sem or code,
            "niveau": niveau,
            "injs_external_id": _texte(item.get("id"), 64),
        }
        objet = SemestreRef.objects.filter(numero=numero).first()
        if objet is None:
            try:
                objet = SemestreRef.objects.create(numero=numero, **valeurs)
            except ValidationError as exc:
                compteur.ignorer(f"semestre refusé ({exc.messages[0] if exc.messages else 'validation'})")
                continue
            compteur.cree += 1
        else:
            _ecrire(objet, valeurs, compteur)
        _tracer(ExternalEntityMapping.EntityType.SEMESTRE, objet, item, "semestres", code)
    return compteur


def _sync_volumes(items: list[dict[str, Any]]) -> _Compteur:
    compteur = _Compteur()
    for item in items:
        intitule = _texte_strict(
            item.get("module") or item.get("intitule_module"), 200, compteur, "intitulé de module"
        )
        if intitule is None:
            continue
        if not intitule:
            compteur.ignorer("intitulé de module absent")
            continue
        formation = _texte_strict(item.get("formation"), 220, compteur, "intitulé de formation")
        if formation is None:
            continue
        module_syget = Module.objects.filter(titre__iexact=intitule).first()
        valeurs = {
            "heures_cm": _entier(item.get("heures_cm"), 0, minimum=0, maximum=9999),
            "heures_td": _entier(item.get("heures_td"), 0, minimum=0, maximum=9999),
            "heures_tp": _entier(item.get("heures_tp"), 0, minimum=0, maximum=9999),
            "heures_stage": _entier(item.get("heures_stage"), 0, minimum=0, maximum=9999),
            "heures_total": _entier(item.get("heures_total"), 0, minimum=0, maximum=9999),
            "source_document": _texte(item.get("source_document"), 255),
            "module_syget": module_syget,
            "injs_external_id": _texte(item.get("id"), 64),
        }
        objet = VolumeHoraireModuleRef.objects.filter(
            formation_intitule=formation, intitule_module=intitule
        ).first()
        if objet is None:
            try:
                objet = VolumeHoraireModuleRef.objects.create(
                    formation_intitule=formation, intitule_module=intitule, **valeurs
                )
            except ValidationError as exc:
                compteur.ignorer(f"volume refusé ({exc.messages[0] if exc.messages else 'validation'})")
                continue
            compteur.cree += 1
        else:
            _ecrire(objet, valeurs, compteur)
        _tracer(
            ExternalEntityMapping.EntityType.VOLUME_HORAIRE,
            objet,
            item,
            "volumes-modules",
            intitule,
            {"formation": formation},
        )
    return compteur


def _sync_vagues(items: list[dict[str, Any]]) -> _Compteur:
    compteur = _Compteur()
    for item in items:
        libelle = _texte_strict(item.get("libelle") or item.get("nom"), 50, compteur, "libellé de vague")
        if libelle is None:
            continue
        if not libelle:
            compteur.ignorer("libellé de vague absent")
            continue
        objet = Vague.objects.filter(libelle__iexact=libelle).first()
        if objet is None:
            try:
                objet = Vague.objects.create(libelle=libelle, actif=True)
            except ValidationError as exc:
                compteur.ignorer(f"vague refusée ({exc.messages[0] if exc.messages else 'validation'})")
                continue
            compteur.cree += 1
        else:
            compteur.inchanges += 1
        _tracer(
            ExternalEntityMapping.EntityType.VAGUE,
            objet,
            item,
            "vagues",
            _texte(item.get("code"), 40) or libelle,
            {
                "ordre": item.get("ordre"),
                "periode_debut": item.get("periode_debut"),
                "periode_fin": item.get("periode_fin"),
                "effectif_prevu": item.get("effectif_prevu"),
                "effectif_reel": item.get("effectif_reel"),
            },
        )
    return compteur


def _resoudre_site(nom: str) -> Site | None:
    nom = _texte(nom, 100)
    if not nom:
        return None
    site = Site.objects.filter(nom__iexact=nom).first()
    if site is None:
        try:
            site = Site.objects.create(nom=nom, actif=True)
        except ValidationError:
            return None
    return site


def _sync_batiments(items: list[dict[str, Any]]) -> _Compteur:
    compteur = _Compteur()
    for item in items:
        nom = _texte_strict(item.get("nom"), 100, compteur, "nom de bâtiment")
        if nom is None:
            continue
        if not nom:
            compteur.ignorer("nom de bâtiment absent ou inutilisable")
            continue
        site = _resoudre_site(item.get("site"))
        objet = Batiment.objects.filter(nom__iexact=nom, site=site).first()
        if objet is None:
            try:
                objet = Batiment.objects.create(nom=nom, site=site, actif=True)
            except ValidationError as exc:
                compteur.ignorer(f"bâtiment refusé ({exc.messages[0] if exc.messages else 'validation'})")
                continue
            compteur.cree += 1
        else:
            compteur.inchanges += 1
        if site is not None:
            _tracer(ExternalEntityMapping.EntityType.SITE, site, {"id": item.get("site_id") or site.nom}, "batiments", site.nom)
        _tracer(ExternalEntityMapping.EntityType.BATIMENT, objet, item, "batiments", nom)
    return compteur


def _sync_salles(items: list[dict[str, Any]]) -> _Compteur:
    compteur = _Compteur()
    for item in items:
        nom = _texte_strict(item.get("nom"), 100, compteur, "nom de salle")
        if nom is None:
            continue
        if not nom:
            compteur.ignorer("nom de salle absent ou inutilisable")
            continue
        batiment = None
        bat_nom = _texte(item.get("batiment"), 100)
        if bat_nom:
            site = _resoudre_site(item.get("site"))
            batiment = Batiment.objects.filter(nom__iexact=bat_nom, site=site).first()
            if batiment is None:
                batiment = Batiment.objects.filter(nom__iexact=bat_nom).first()
        capacite = _entier(item.get("capacite"), 25, minimum=1, maximum=99999)
        objet = Salle.objects.filter(nom__iexact=nom).first()
        if objet is None:
            try:
                objet = Salle.objects.create(nom=nom, batiment=batiment, capacite_max=capacite, actif=True)
            except ValidationError as exc:
                compteur.ignorer(f"salle refusée ({exc.messages[0] if exc.messages else 'validation'})")
                continue
            compteur.cree += 1
        else:
            valeurs = {"capacite_max": capacite}
            if batiment is not None and objet.batiment_id != batiment.pk:
                valeurs["batiment"] = batiment
            if valeurs:
                _ecrire(objet, valeurs, compteur)
            else:
                compteur.inchanges += 1
        _tracer(
            ExternalEntityMapping.EntityType.SALLE,
            objet,
            item,
            "salles",
            _texte(item.get("code"), 40) or nom,
            {"type_lieu": _texte(item.get("type_lieu"), 20), "batiment": bat_nom},
        )
    return compteur


_SYNC_PAR_SLUG = {
    "types-formation": _sync_types_formation,
    "modules-officiels": _sync_modules,
    "niveaux": _sync_niveaux,
    "semestres": _sync_semestres,
    "volumes-modules": _sync_volumes,
    "vagues": _sync_vagues,
    "batiments": _sync_batiments,
    "salles": _sync_salles,
}

_TOTAL_APRES = {
    "types-formation": lambda: TypeFormation.objects.count(),
    "modules-officiels": lambda: Module.objects.count(),
    "niveaux": lambda: NiveauRef.objects.count(),
    "semestres": lambda: SemestreRef.objects.count(),
    "volumes-modules": lambda: VolumeHoraireModuleRef.objects.count(),
    "vagues": lambda: Vague.objects.count(),
    "batiments": lambda: Batiment.objects.count(),
    "salles": lambda: Salle.objects.count(),
}


def _items_de(payload: dict[str, Any], slug: str) -> list[dict[str, Any]]:
    """Accepte `{liaisons: {slug: {items: [...]}}}`, `{liaisons: {slug: [...]}}` ou `{slug: [...]}`."""
    liaisons = payload.get("liaisons") if isinstance(payload.get("liaisons"), dict) else payload
    entree = liaisons.get(slug)
    if isinstance(entree, dict):
        entree = entree.get("items")
    return [item for item in (entree or []) if isinstance(item, dict)]


@transaction.atomic
def synchroniser_parametrage_depuis_referentiels(payload: dict[str, Any]) -> dict[str, Any]:
    """Remplit les sections du Paramétrage SYGET depuis le payload référentiels.

    Chaque section présente dans le payload est rejouée de façon idempotente ;
    une section absente du payload n'est pas touchée (ni purgée, ni modifiée).
    """
    if not isinstance(payload, dict):
        raise ValueError("payload de synchronisation invalide")

    sections: list[dict[str, Any]] = []
    synthese = {"cree": 0, "mis_a_jour": 0, "inchanges": 0, "ignores": 0, "sections_traitees": 0}
    for liaison in LIAISONS_PARAMETRAGE:
        slug = liaison["slug"]
        items = _items_de(payload, slug)
        if not items:
            continue
        compteur = _SYNC_PAR_SLUG[slug](items)
        synthese["sections_traitees"] += 1
        for cle in ("cree", "mis_a_jour", "inchanges", "ignores"):
            synthese[cle] += getattr(compteur, cle)
        sections.append(
            {
                **liaison,
                "recus": len(items),
                **compteur.as_dict(),
                "total_apres": _TOTAL_APRES[slug](),
            }
        )
    resultat = {
        "source": SOURCE_LIBELLE,
        "pousse_le": _texte(payload.get("pousse_le"), 40),
        "sections": sections,
        "synthese": synthese,
    }
    logger.info(
        "Paramétrage rempli depuis les référentiels INJS LMD : %s section(s), %s créé(s), %s mis à jour.",
        synthese["sections_traitees"],
        synthese["cree"],
        synthese["mis_a_jour"],
    )
    return resultat


def etat_parametrage_referentiels() -> dict[str, Any]:
    """État courant des huit liaisons : effectifs SYGET et part tracée référentiel."""
    sections = []
    for liaison in LIAISONS_PARAMETRAGE:
        slug = liaison["slug"]
        traces = ExternalEntityMapping.objects.filter(
            source_system=ExternalEntityMapping.SourceSystem.INJS_LMD,
            metadata__liaison=slug,
        ).count()
        sections.append({**liaison, "total": _TOTAL_APRES[slug](), "traces_referentiel": traces})
    return {
        "source": SOURCE_LIBELLE,
        "sections": sections,
        "synthese": {
            "total": sum(section["total"] for section in sections),
            "traces_referentiel": sum(section["traces_referentiel"] for section in sections),
        },
    }
