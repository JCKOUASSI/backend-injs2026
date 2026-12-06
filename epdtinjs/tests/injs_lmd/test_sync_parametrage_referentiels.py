"""Remplissage du Paramétrage SYGET depuis le Tableau de bord Référentiels.

Contrat vérifié ici : `docs/liaisons-referentiels-syget.md`. Les huit liaisons
sont upsertées de façon idempotente et **non destructive** (rien n'est supprimé
ni désactivé, les champs non sourcés ne sont pas réécrits), chaque valeur écrite
est tracée dans `ExternalEntityMapping` avec la liaison d'origine.
"""

from __future__ import annotations

import json

import pytest
from django.contrib.auth import get_user_model
from django.urls import reverse

from apps.injs_lmd.models import (
    ExternalEntityMapping,
    NiveauRef,
    SemestreRef,
    VolumeHoraireModuleRef,
)
from apps.injs_lmd.services.sync_parametrage import (
    LIAISONS_PARAMETRAGE,
    etat_parametrage_referentiels,
    synchroniser_parametrage_depuis_referentiels,
)
from apps.parametrage.models import Batiment, Salle, Site, Vague
from apps.referentiels.models import Module, Specialite, TypeFormation

CHEMIN_API = "/api/interop/parametrage/referentiels/"


def payload(**sections) -> dict:
    """Payload minimal au format poussé par INJS LMD (`syget.push_parametrage`)."""
    complet = {
        "types-formation": [
            {"id": 1, "code": "LICENCE", "libelle": "Licence"},
            {"id": 2, "code": "MASTER", "libelle": "Master"},
        ],
        "modules-officiels": [
            {
                "id": 11,
                "intitule": "Anatomie fonctionnelle",
                "filiere_code": "APA",
                "semestre": "S1-S3",
                "specialite_code": "GENERAL",
                "specialite_libelle": "Général / non classé",
            },
            {
                "id": 12,
                "intitule": "Ergonomie",
                "filiere_code": "APA",
                "semestre": "S4-S6",
                "specialite_code": "GENERAL",
                "specialite_libelle": "Général / non classé",
            },
        ],
        "niveaux": [
            {"id": 21, "code": "M2", "libelle": "Master 2", "cycle": "MASTER", "ordre": 5, "credits": 60},
            {"id": 22, "code": "D1", "libelle": "Doctorat 1", "cycle": "DOCTORAT", "ordre": 6, "credits": 60},
        ],
        "semestres": [
            {"id": 31, "numero": 10, "code": "S10", "libelle": "Semestre 10", "niveau_code": "M2"},
            {"id": 32, "numero": 11, "code": "S11", "libelle": "Semestre 11", "niveau_code": "D1"},
        ],
        "volumes-modules": [
            {
                "id": 41,
                "module": "Anatomie fonctionnelle",
                "formation": "ACTIVITÉS PHYSIQUES ADAPTÉES — LICENCE",
                "heures_cm": 20,
                "heures_td": 10,
                "heures_tp": 15,
                "heures_stage": None,
                "heures_total": 45,
                "source_document": "Modéliser les volumes horaires",
            },
        ],
        "vagues": [
            {"id": 51, "code": "VAGUE_1", "libelle": "PREMIERE VAGUE", "ordre": 1},
        ],
        "batiments": [
            {"id": 61, "nom": "Bâtiment LMD", "site": "INJS Marcory", "site_id": 71},
        ],
        "salles": [
            {"id": 81, "code": "AMP-002", "nom": "Amphi 300 places", "batiment": "Bâtiment LMD",
             "site": "INJS Marcory", "capacite": 300, "type_lieu": "AMPHI"},
        ],
    }
    complet.update(sections)
    return {
        "source": "Tableau de bord — Référentiels INJS LMD",
        "pousse_le": "2026-12-06T12:00:00+00:00",
        "liaisons": {slug: {"items": items} for slug, items in complet.items()},
    }


@pytest.fixture
def superutilisateur(db):
    return get_user_model().objects.create_superuser("admin_sync", "admin@exemple.test", "testpass123")


class TestContratDesLiaisons:
    def test_les_huit_liaisons_du_registre_sont_servies(self):
        assert [liaison["slug"] for liaison in LIAISONS_PARAMETRAGE] == [
            "types-formation",
            "modules-officiels",
            "niveaux",
            "semestres",
            "volumes-modules",
            "vagues",
            "batiments",
            "salles",
        ]

    def test_les_lieux_pedagogiques_couvrent_batiments_et_salles(self):
        lieux = [liaison for liaison in LIAISONS_PARAMETRAGE if liaison["section"] == "Lieux pédagogiques"]
        assert {liaison["slug"] for liaison in lieux} == {"batiments", "salles"}
        assert {liaison["ancre"] for liaison in lieux} == {"lieux-pedagogiques"}


class TestRemplissage:
    def test_les_huit_sections_sont_remplies(self, db):
        resultat = synchroniser_parametrage_depuis_referentiels(payload())

        assert resultat["synthese"]["sections_traitees"] == 8
        assert TypeFormation.objects.filter(code="LICENCE", libelle="Licence").exists()
        assert Module.objects.filter(titre="Ergonomie").exists()
        assert NiveauRef.objects.filter(code="D1", cycle="DOCTORAT", ordre=6).exists()
        assert SemestreRef.objects.filter(numero=11, code="S11", niveau__code="D1").exists()
        volume = VolumeHoraireModuleRef.objects.get(intitule_module="Anatomie fonctionnelle")
        assert (volume.heures_cm, volume.heures_td, volume.heures_tp, volume.heures_total) == (20, 10, 15, 45)
        assert volume.module_syget is not None, "le module SYGET homonyme doit être reconnu"
        assert Vague.objects.filter(libelle="PREMIERE VAGUE").exists()
        assert Batiment.objects.filter(nom="Bâtiment LMD", site__nom="INJS Marcory").exists()
        salle = Salle.objects.get(nom="Amphi 300 places")
        assert (salle.capacite_max, salle.batiment.nom) == (300, "Bâtiment LMD")

    def test_rejeu_idempotent(self, db):
        synchroniser_parametrage_depuis_referentiels(payload())
        second = synchroniser_parametrage_depuis_referentiels(payload())

        assert second["synthese"]["cree"] == 0
        assert second["synthese"]["mis_a_jour"] == 0
        assert second["synthese"]["ignores"] == 0
        assert TypeFormation.objects.filter(code="LICENCE").count() == 1
        assert Salle.objects.filter(nom="Amphi 300 places").count() == 1

    def test_rien_n_est_supprime_ni_desactive(self, db):
        # Effectifs avant : la synchronisation ne doit rien retirer.
        avant = {
            "types": TypeFormation.objects.count(),
            "vagues": Vague.objects.count(),
            "salles": Salle.objects.count(),
        }
        Vague.objects.create(libelle="VAGUE LOCALE 2025", actif=False)
        TypeFormation.objects.create(code="TYPE_LOCAL", libelle="Type local hors référentiel")
        module_local = Module.objects.create(
            titre="Module local sensible", actif=False, specialite=Specialite.objects.get(code="GENERAL")
        )

        synchroniser_parametrage_depuis_referentiels(payload())

        assert Vague.objects.get(libelle="VAGUE LOCALE 2025").actif is False
        assert TypeFormation.objects.filter(code="TYPE_LOCAL").exists()
        module_local.refresh_from_db()
        assert module_local.actif is False
        assert TypeFormation.objects.count() >= avant["types"] + 3
        assert Vague.objects.count() >= avant["vagues"] + 2
        assert Salle.objects.count() >= avant["salles"] + 1

    def test_la_specialite_d_un_module_existant_n_est_pas_reecrite(self, db):
        speciale = Specialite.objects.create(code="SPEC-LOCALE", libelle="Spécialité locale")
        Module.objects.create(titre="Ergonomie", actif=True, specialite=speciale)

        synchroniser_parametrage_depuis_referentiels(payload())

        assert Module.objects.get(titre="Ergonomie").specialite == speciale

    def test_une_valeur_trop_longue_est_rejetee_sans_troncature(self, db):
        nom_trop_long = "S" + "x" * 140
        resultat = synchroniser_parametrage_depuis_referentiels(
            payload(salles=[{"id": 82, "nom": nom_trop_long, "capacite": 10}])
        )
        section = next(s for s in resultat["sections"] if s["slug"] == "salles")

        assert section["cree"] == 0
        assert section["ignores"] == 1
        assert any("trop long" in motif for motif in section["motifs"])
        assert not Salle.objects.filter(nom__startswith="Sxxx").exists()

    def test_plusieurs_valeurs_injs_pour_un_meme_module_sont_aggrees(self, db):
        resultat = synchroniser_parametrage_depuis_referentiels(
            payload(
                **{
                    "modules-officiels": [
                        {"id": 91, "intitule": "Ergonomie", "specialite_code": "GENERAL"},
                        {"id": 92, "intitule": "ergonomie ", "specialite_code": "GENERAL"},
                    ]
                }
            )
        )
        section = next(s for s in resultat["sections"] if s["slug"] == "modules-officiels")
        mapping = ExternalEntityMapping.objects.get(
            entity_type=ExternalEntityMapping.EntityType.MODULE,
            source_system=ExternalEntityMapping.SourceSystem.INJS_LMD,
            code_metier__iexact="Ergonomie",
        )

        assert section["cree"] == 1, "un seul module SYGET pour les deux valeurs INJS"
        assert Module.objects.filter(titre__iexact="ergonomie").count() == 1
        assert sorted(mapping.metadata["injs_ids"]) == ["91", "92"]
        assert mapping.metadata["liaison"] == "modules-officiels"

    def test_provenance_tracee_par_liaison(self, db):
        synchroniser_parametrage_depuis_referentiels(payload())
        etat = etat_parametrage_referentiels()

        par_slug = {section["slug"]: section for section in etat["sections"]}
        assert par_slug["vagues"]["traces_referentiel"] == 1
        assert par_slug["salles"]["traces_referentiel"] == 1
        assert par_slug["volumes-modules"]["traces_referentiel"] == 1
        assert etat["synthese"]["traces_referentiel"] >= 8

    def test_une_section_absente_du_payload_n_est_pas_touchee(self, db):
        types_avant = TypeFormation.objects.count()
        salles_avant = Salle.objects.count()
        Vague.objects.create(libelle="VAGUE LOCALE 2025")
        vagues_avant = Vague.objects.count()

        resultat = synchroniser_parametrage_depuis_referentiels(
            {"liaisons": {"vagues": {"items": [{"id": 51, "libelle": "PREMIERE VAGUE"}]}}}
        )

        assert resultat["synthese"]["sections_traitees"] == 1
        assert [section["slug"] for section in resultat["sections"]] == ["vagues"]
        assert Vague.objects.count() == vagues_avant + 1
        # Les sections absentes du payload ne sont ni créées ni purgées.
        assert TypeFormation.objects.count() == types_avant
        assert Salle.objects.count() == salles_avant


class TestEndpointInterop:
    def test_anonyme_refuse(self, db, client):
        reponse = client.post(
            CHEMIN_API, data=json.dumps(payload()), content_type="application/json"
        )
        assert reponse.status_code == 401

    def test_jeton_de_service_accepte(self, db, client, settings):
        settings.SYGET_INTEROP_API_TOKEN = "jeton-test"
        reponse = client.post(
            CHEMIN_API,
            data=json.dumps(payload()),
            content_type="application/json",
            HTTP_AUTHORIZATION="Bearer jeton-test",
        )
        assert reponse.status_code == 200
        assert reponse.json()["synthese"]["sections_traitees"] == 8

    def test_session_admin_accepte(self, db, client, superutilisateur):
        client.force_login(superutilisateur)
        reponse = client.post(
            CHEMIN_API, data=json.dumps(payload()), content_type="application/json"
        )
        assert reponse.status_code == 200
        assert reponse.json()["synthese"]["cree"] > 0

    def test_payload_vide_refuse_avec_les_liaisons_attendues(self, db, client, settings):
        settings.SYGET_INTEROP_API_TOKEN = "jeton-test"
        reponse = client.post(
            CHEMIN_API, data="{}", content_type="application/json", HTTP_X_INTEROP_TOKEN="jeton-test"
        )
        assert reponse.status_code == 400
        assert "types-formation" in reponse.json()["liaisons_attendues"]

    def test_lecture_de_l_etat(self, db, client, superutilisateur):
        synchroniser_parametrage_depuis_referentiels(payload())
        client.force_login(superutilisateur)
        reponse = client.get(CHEMIN_API)
        assert reponse.status_code == 200
        sections = {section["slug"]: section for section in reponse.json()["sections"]}
        assert sections["niveaux"]["total"] >= 2
        assert sections["volumes-modules"]["traces_referentiel"] == 1


class TestAffichageParametrage:
    def test_la_page_affiche_provenance_et_volumes_du_referentiel(self, db, client, superutilisateur):
        synchroniser_parametrage_depuis_referentiels(payload())
        client.force_login(superutilisateur)

        corps = client.get(reverse("parametrage:index")).content.decode()

        assert "Source : Référentiels › Tableau de bord › Types de formation" in corps
        assert "2 valeurs synchronisées" in corps, "le compteur de provenance doit apparaître"
        assert "Volumes horaires publiés par le Tableau de bord Référentiels" in corps
        assert "Anatomie fonctionnelle" in corps
        assert "45h" in corps
