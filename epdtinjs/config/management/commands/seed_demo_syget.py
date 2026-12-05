"""Scénario de démonstration SYGET-INJS identique aux captures de production.

Reproduit le jeu de données de référence (syget-injs.abidjan.ci) fourni par le
client : 1 formation FAC « Formation Continue des Cadres Sportifs — Session
INJS » (vague 2026-A), 40 auditeurs, 6 formateurs, 3 groupes (A3_GROUPE1,
A3_GROUPE2, A4_GROUPE1), 36 séances planifiées sans chevauchement, 6 salles
sur 2 sites, paramètres du moteur (25 auditeurs/groupe, 08:00-12:00 /
13:00-17:00, poids 10/2/1, plafond 2 séances/jour), journal d'audit (2 exports)
et scénario de simulation sauvegardé.

Idempotent : le scénario précédent est supprimé puis recréé.
"""

from __future__ import annotations

import datetime

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from apps.auditeurs.models import Auditeur
from apps.formations.models import (
    AffectationFormateurGroupe,
    Formation,
    FormationModule,
    FormationPeriode,
    Formateur,
    Inscription,
)
from apps.groupes.models import ConfigGroupe, Groupe, GroupeAuditeur, JourCours
from apps.injs_lmd.models import SeancePublicationRegistry
from apps.parametrage.models import (
    Batiment,
    Grade,
    ParametreGeneral,
    Salle,
    Site,
    Vague,
)
from apps.referentiels.models import Module, Specialite, TypeFormation
from apps.seances.models import PlanningAuditLog, Seance
from apps.simulation.models import ScenarioSimulation

INTITULE = "Formation Continue des Cadres Sportifs — Session INJS"

SPECIALITES = {
    "PEDAGO": "Pédagogie & Sciences de l'Éducation",
    "MGMT": "Management & Gestion des Organisations",
    "PHYSIO": "Physiologie & Sciences du Sport",
    "DROIT": "Droit, Éthique & Législation Sportive",
}

MODULES = [
    ("Didactique des APS et Pédagogie", "PEDAGO", 16),
    ("Management des Organisations Sportives", "MGMT", 12),
    ("Physiologie de l'Effort et Planification", "PHYSIO", 12),
    ("Éthique, Déontologie et Législation Sportive", "DROIT", 8),
]

FORMATEURS = [
    ("+2250708112204", "BAMBA", "Fatoumata", "f.bamba@injs.ci", ["DROIT"]),
    ("+2250708112206", "DIALLO", "Ibrahim", "i.diallo@injs.ci", ["DROIT", "PHYSIO"]),
    ("+2250708112202", "KONAN", "Aya Marie", "am.konan@injs.ci", ["MGMT"]),
    ("+2250708112201", "KOUASSI", "Jean-Claude", "jc.kouassi@injs.ci", ["PEDAGO"]),
    ("+2250708112203", "TRAORE", "Moussa", "m.traore@injs.ci", ["PHYSIO"]),
    ("+2250708112205", "YAO", "Kouadio Serge", "ks.yao@injs.ci", ["MGMT", "PEDAGO"]),
]

# 40 auditeurs : les 12 visibles sur la capture de production + 28 cohérents
# (matricules INJS-2026-NNNN, téléphone +2250102030NNN, catégorie A).
AUDITEURS = [
    ("0040", "ABOLOU", "Nadine", "F", "A4", "Direct",),
    ("0007", "AKA", "Brou Michel", "M", "A3", "Professionnel"),
    ("0009", "ASSI", "Yapo Franck", "M", "A3", "Professionnel"),
    ("0026", "BAHI", "Gnahoré", "M", "A3", "Direct"),
    ("0011", "BLE", "Goué Serge", "M", "A3", "Professionnel"),
    ("0021", "BROU", "Adjoua Clarisse", "F", "A3", "Professionnel"),
    ("0018", "CAMARA", "Maimouna", "F", "A3", "Direct"),
    ("0024", "CISSE", "Massandjé", "F", "A3", "Direct"),
    ("0006", "COULIBALY", "Salimata", "F", "A3", "Direct"),
    ("0027", "DIGBEU", "Zézé", "M", "A3", "Professionnel"),
    ("0012", "DIOMANDE", "Kadiatou", "F", "A3", "Direct"),
    ("0017", "DJE", "Bi Tra", "M", "A3", "Professionnel"),
    ("0001", "EBRIN", "Koffi Armand", "M", "A3", "Direct"),
    ("0002", "EHOUA", "Yao Prudence", "M", "A3", "Professionnel"),
    ("0003", "ELLA", "Marie Louise", "F", "A3", "Direct"),
    ("0004", "FADIGA", "Tanoh Eric", "M", "A3", "Professionnel"),
    ("0005", "GBAKA", "Aya Victoire", "F", "A3", "Direct"),
    ("0008", "KADJI", "Serge Alain", "M", "A3", "Professionnel"),
    ("0010", "KACOU", "Monique Selma", "F", "A3", "Direct"),
    ("0013", "DOSSO", "Fatogoma Issa", "M", "A3", "Professionnel"),
    ("0014", "EHUI", "Christelle Nadège", "F", "A3", "Direct"),
    ("0015", "ESSIS", "Beu Roland", "M", "A3", "Professionnel"),
    ("0016", "GNAMKEY", "Louise Angélique", "F", "A3", "Direct"),
    ("0019", "KIPRE", "Gnagna Bernadette", "F", "A3", "Professionnel"),
    ("0020", "KOFFI", "N'Guessan Marcel", "M", "A3", "Direct"),
    ("0022", "KOUADIO", "Yao Béatrice", "F", "A3", "Professionnel"),
    ("0023", "KOUAME", "N'Dri Constant", "M", "A3", "Direct"),
    ("0025", "KOUASSI", "Aya Solange", "F", "A3", "Professionnel"),
    ("0028", "GBAGBO", "Michel Armand", "M", "A4", "Direct"),
    ("0029", "GORO", "Awa Bintou", "F", "A4", "Professionnel"),
    ("0030", "KONE", "Souleymane Drissa", "M", "A4", "Direct"),
    ("0031", "MAIGA", "Aminata Zeinab", "F", "A4", "Professionnel"),
    ("0032", "MENSAH", "Koku Patrice", "M", "A4", "Direct"),
    ("0033", "N'GUESSAN", "Affoué Rita", "F", "A4", "Professionnel"),
    ("0034", "OUATTARA", "Seydou Karim", "M", "A4", "Direct"),
    ("0035", "SANGARE", "Mariatou Kadidja", "F", "A4", "Professionnel"),
    ("0036", "SIDIBE", "Moussa Fernand", "M", "A4", "Direct"),
    ("0037", "TOURE", "Aissata Julienne", "F", "A4", "Professionnel"),
    ("0038", "YAO", "Kouassi Thérèse", "F", "A4", "Direct"),
    ("0039", "ZADI", "N'Cho Hyppolite", "M", "A3", "Professionnel"),
]

SALLES = [
    ("Campus INJS Marcory", "Bâtiment Académique A", "Amphithéâtre Laurent Pokou", 80),
    ("Campus INJS Marcory", "Bâtiment Académique A", "Salle A101", 30),
    ("Campus INJS Marcory", "Bâtiment Académique A", "Salle A102", 30),
    ("Campus INJS Marcory", "Bâtiment Pédagogique B", "Salle B201", 25),
    ("Campus INJS Marcory", "Bâtiment Pédagogique B", "Salle B202", 25),
    ("Complexe Pédagogique Annexe", "Pavillon Formation Continue", "Salle C01", 35),
]

# Pattern hebdomadaire identique à la capture : 12 séances de 4 h par groupe.
PATTERN = [
    # (index jour, matin/après-midi, index module)
    (0, "M", 0), (0, "S", 0), (1, "M", 0), (1, "S", 0),
    (2, "M", 1), (2, "S", 1), (3, "M", 1),
    (4, "M", 2), (4, "S", 2), (5, "M", 2),
    (6, "M", 3), (6, "S", 3),
]
JOURS_G1 = [
    datetime.date(2026, 11, 2), datetime.date(2026, 11, 3), datetime.date(2026, 11, 4),
    datetime.date(2026, 11, 5), datetime.date(2026, 11, 6), datetime.date(2026, 11, 9),
    datetime.date(2026, 11, 10),
]
DECALAGES = {"A3_GROUPE1": 0, "A3_GROUPE2": 14, "A4_GROUPE1": 28}
SALLES_PAR_GROUPE = {
    "A3_GROUPE1": {0: "Salle B201", 1: "Salle B202", 2: "Salle B202", 3: "Salle B201"},
    "A3_GROUPE2": {0: "Salle A101", 1: "Salle A102", 2: "Salle A102", 3: "Salle A101"},
    "A4_GROUPE1": {0: "Amphithéâtre Laurent Pokou", 1: "Salle C01", 2: "Salle C01", 3: "Amphithéâtre Laurent Pokou"},
}
AFFECTATIONS = {
    "A3_GROUPE1": {0: "KOUASSI", 1: "KONAN", 2: "DIALLO", 3: "BAMBA"},
    "A3_GROUPE2": {0: "YAO", 1: "YAO", 2: "TRAORE", 3: "BAMBA"},
    "A4_GROUPE1": {0: "TRAORE", 1: "KONAN", 2: "DIALLO", 3: "YAO"},
}


class Command(BaseCommand):
    help = "Crée (ou recrée) le scénario de démonstration SYGET conforme aux captures de production."

    @transaction.atomic
    def handle(self, *args, **options):
        self._purge()
        # Compte de démonstration « enseignant référent » (volumétrie admin des
        # captures : « 2 comptes (admin, rup_pedago) »).
        from django.contrib.auth import get_user_model
        from django.contrib.auth.models import Group

        User = get_user_model()
        rup, created = User.objects.get_or_create(
            username="rup_pedago",
            defaults={"is_active": True, "is_staff": True},
        )
        if created:
            rup.set_password("rup_pedago123")
            rup.save()
        groupe_rup = Group.objects.filter(name="RUP_EDT").first()
        if groupe_rup and not rup.groups.filter(pk=groupe_rup.pk).exists():
            rup.groups.add(groupe_rup)
        specialites = {
            code: Specialite.objects.create(code=code, libelle=libelle)
            for code, libelle in SPECIALITES.items()
        }
        for grade in ("A1", "A2", "A3", "A4", "A5"):
            Grade.objects.update_or_create(libelle=grade, defaults={"ordre": int(grade[1]), "actif": True})
        for vague in ("2024-A", "2025-A", "2025-B", "2026-A", "2026-B"):
            Vague.objects.update_or_create(libelle=vague, defaults={"actif": True})
        type_fac, _ = TypeFormation.objects.get_or_create(code="FAC", defaults={"libelle": "Formation Approfondie Continue"})
        TypeFormation.objects.get_or_create(code="FPC", defaults={"libelle": "Formation Professionnelle Continue"})

        sites = {}
        batiments = {}
        salles = {}
        for site_nom, batiment_nom, salle_nom, capacite in SALLES:
            if site_nom not in sites:
                sites[site_nom] = Site.objects.create(nom=site_nom)
            cle_batiment = (site_nom, batiment_nom)
            if cle_batiment not in batiments:
                batiments[cle_batiment] = Batiment.objects.create(site=sites[site_nom], nom=batiment_nom)
            salles[salle_nom] = Salle.objects.create(
                batiment=batiments[cle_batiment], nom=salle_nom, capacite_max=capacite
            )

        params, _ = ParametreGeneral.objects.get_or_create()
        params.max_auditeurs_groupe_defaut = 25
        params.matin_heure_debut_defaut = datetime.time(8, 0)
        params.matin_heure_fin_defaut = datetime.time(12, 0)
        params.soir_heure_debut_defaut = datetime.time(13, 0)
        params.soir_heure_fin_defaut = datetime.time(17, 0)
        params.jours_defaut = [0, 1, 2, 3, 4]
        params.duree_seance_defaut_minutes = 240
        params.max_seances_par_jour_defaut = 2
        params.poids_score_ecart_capacite = 10
        params.poids_score_rotation_module = 2
        params.poids_score_equilibrage_global = 1
        params.marge_simulation_pct = 20
        params.save()

        formateurs = {}
        for numero, nom, prenom, email, specs in FORMATEURS:
            formateur = Formateur.objects.create(
                numero=numero, nom=nom, prenom=prenom, email=email,
                telephone=numero, organisation="INJS Abidjan",
            )
            formateur.specialites.set([specialites[s] for s in specs])
            formateurs[nom] = formateur

        modules = {}
        for titre, spec, _volume in MODULES:
            modules[titre] = Module.objects.create(titre=titre, specialite=specialites[spec])

        formation = Formation.objects.create(
            type_formation=type_fac,
            intitule=INTITULE,
            vague="2026-A",
            date_debut=datetime.date(2026, 11, 2),
            date_fin=datetime.date(2026, 12, 18),
        )
        periode = formation.periodes.create(
            libelle="Session unique", date_debut=datetime.date(2026, 11, 2),
            date_fin=datetime.date(2026, 12, 18), ordre=1,
        )
        formation_modules = [
            FormationModule.objects.create(
                formation=formation, periode=periode, module=modules[titre], volume_horaire=volume
            )
            for titre, _spec, volume in MODULES
        ]

        auditeurs = []
        for suffixe, nom, prenom, sexe, grade, concours in AUDITEURS:
            auditeurs.append(
                Auditeur.objects.create(
                    matricule=f"INJS-2026-{suffixe}",
                    nom=nom,
                    prenom=prenom,
                    genre=sexe,
                    grade=grade,
                    categorie="A",
                    type_concours=concours,
                    telephone_1=f"+225010203{suffixe}",
                )
            )
        for auditeur in auditeurs:
            for fm in formation_modules:
                Inscription.objects.create(formation_module=fm, auditeur=auditeur)

        # Composition explicite : les auditeurs visibles en capture de production
        # (page 1 du répertoire) doivent porter le groupe affiché ; le reste complète.
        par_suffixe = {a.matricule[-4:]: a for a in auditeurs}
        composition_suffixes = {
            "A3_GROUPE1": [
                "0007", "0026", "0011", "0024", "0027", "0012",
                "0001", "0002", "0003", "0004", "0005", "0008", "0010", "0013",
            ],
            "A3_GROUPE2": [
                "0009", "0021", "0018", "0006", "0017",
                "0014", "0015", "0016", "0019", "0020", "0022", "0023", "0025", "0039",
            ],
            "A4_GROUPE1": [
                "0040", "0028", "0029", "0030", "0031", "0032",
                "0033", "0034", "0035", "0036", "0037", "0038",
            ],
        }
        composition = {
            nom: [par_suffixe[suf] for suf in suffixes]
            for nom, suffixes in composition_suffixes.items()
        }
        groupes = {}
        for nom_groupe, membres in composition.items():
            groupe = Groupe.objects.create(formation=formation, nom=nom_groupe, max_auditeurs=25)
            ConfigGroupe.objects.create(groupe=groupe)
            for jour in range(5):
                JourCours.objects.create(groupe=groupe, jour=jour)
            for auditeur in membres:
                GroupeAuditeur.objects.create(groupe=groupe, auditeur=auditeur)
            groupes[nom_groupe] = groupe

        module_par_index = [modules[titre] for titre, _spec, _volume in MODULES]
        for nom_groupe, groupe in groupes.items():
            for index_module, titre in enumerate([m[0] for m in MODULES]):
                formateur = formateurs[AFFECTATIONS[nom_groupe][index_module]]
                AffectationFormateurGroupe.objects.create(
                    groupe=groupe, module=module_par_index[index_module], formateur=formateur
                )
            for index_jour, creneau, index_module in PATTERN:
                module = module_par_index[index_module]
                formateur = formateurs[AFFECTATIONS[nom_groupe][index_module]]
                salle_nom = SALLES_PAR_GROUPE[nom_groupe][index_module]
                salle = salles[salle_nom]
                date = JOURS_G1[index_jour] + datetime.timedelta(days=DECALAGES[nom_groupe])
                matin = creneau == "M"
                Seance.objects.create(
                    groupe=groupe,
                    module=module,
                    date=date,
                    heure_debut=datetime.time(8, 0) if matin else datetime.time(13, 0),
                    heure_fin=datetime.time(12, 0) if matin else datetime.time(17, 0),
                    duree_minutes=240,
                    salle=salle,
                    salle_nom=salle_nom,
                    batiment_nom=salle.batiment.nom,
                    site_nom=salle.batiment.site.nom,
                    formateur_nom=formateur.nom,
                    formateur_prenom=formateur.prenom,
                    formateur_numero=formateur.numero,
                    formateur_email=formateur.email,
                    formateur_telephone=formateur.telephone,
                    formateur_organisation=formateur.organisation,
                    formateur_referentiel=formateur,
                )

        admin = get_user_model().objects.filter(username="admin").first()
        if admin is None:
            admin = get_user_model().objects.create_superuser("admin", "admin@injs.ci", "admin123")
        for details in (
            {"format_export": "seances", "scope": "formation_zip"},
            {"format_export": "docx_synthese_up", "scope": "formation"},
        ):
            log = PlanningAuditLog.objects.create(actor=admin, action="EXPORT", details=details)
            PlanningAuditLog.objects.filter(pk=log.pk).update(
                created_at=timezone.make_aware(datetime.datetime(2026, 11, 25, 18, 41))
            )

        ScenarioSimulation.objects.create(
            auteur=admin,
            libelle="Scénario Rentrée INJS 2026-2027 (Cohorte 40 auditeurs)",
            marge_pct=20,
            payload=[{
                "formation_id": formation.pk,
                "intitule": INTITULE,
                "nb_groupes": 3,
                "capacite_groupe": 25,
                "nb_modules": 4,
                "heures_par_module": 12,
                "nb_salles": 6,
                "capacite_salle_moyenne": 37,
                "tolerance_capacite_pct": 20,
                "duree_creneau_heures": 4,
                "creneaux_par_jour": 2,
                "max_salles_simultanees_module": 3,
            }],
        )
        self._publier_deux_seances()
        self.stdout.write(self.style.SUCCESS(
            f"Scénario SYGET créé : {Auditeur.objects.count()} auditeurs, "
            f"{Groupe.objects.count()} groupes, {Seance.objects.count()} séances."
        ))

    def _publier_deux_seances(self):
        """Alimente le registre Interop INJS LMD avec deux séances publiées."""
        from apps.injs_lmd.services.sync_presences import publier_seance

        for seance in Seance.objects.filter(groupe__nom="A3_GROUPE1").order_by("date", "heure_debut")[:2]:
            try:
                publier_seance(seance)
            except Exception:  # le webhook INJS LMD peut être injoignable en démo
                continue

    def _purge(self):
        # Base de démonstration : on repart du scénario de référence uniquement.
        # Ordre imposé par les FK PROTECT (registre Interop, périodes, groupes).
        SeancePublicationRegistry.objects.all().delete()
        FormationModule.objects.all().delete()
        FormationPeriode.objects.all().delete()
        Groupe.objects.all().delete()
        Formation.objects.all().delete()
        Auditeur.objects.filter(matricule__startswith="INJS-2026-").delete()
        Formateur.objects.filter(numero__startswith="+22507081122").delete()
        ScenarioSimulation.objects.filter(libelle__startswith="Scénario Rentrée INJS").delete()
        PlanningAuditLog.objects.filter(details__scope="formation_zip").delete()
        PlanningAuditLog.objects.filter(details__scope="formation").delete()
        # Référentiels du scénario : recréés propres (unicité site/bâtiment/salle).
        Salle.objects.filter(nom__in=[s[2] for s in SALLES]).delete()
        Batiment.objects.filter(nom__in=[s[1] for s in SALLES]).delete()
        Site.objects.filter(nom__in=[s[0] for s in SALLES]).delete()
        Module.objects.filter(titre__in=[m[0] for m in MODULES]).delete()
        Specialite.objects.filter(code__in=list(SPECIALITES)).delete()
        # Référentiels parasites hors scénario de démonstration (captures :
        # 2 types, 5 grades, 5 vagues actifs).
        TypeFormation.objects.exclude(code__in=["FAC", "FPC"]).delete()
        Vague.objects.exclude(
            libelle__in=["2024-A", "2025-A", "2025-B", "2026-A", "2026-B"]
        ).delete()
        Grade.objects.exclude(libelle__in=["A1", "A2", "A3", "A4", "A5"]).delete()
        # pk stables d'un re-seed à l'autre (URLs identiques aux captures :
        # /seances/groupe/1/, /formations/1/…) : on remet les compteurs à zéro.
        from django.db import connection

        if connection.vendor == "sqlite":
            with connection.cursor() as cur:
                cur.execute("DELETE FROM sqlite_sequence")
