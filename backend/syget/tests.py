import datetime

from django.contrib.auth import get_user_model
from django.test import RequestFactory, TestCase
from rest_framework.test import APIClient

from syget.proxy_views import (
    _EMBED_HIDE_NAV_CSS,
    _csrf_relaye,
    _sso_username,
    _strip_sso_params,
)

from syget.models import (
    SygetFormation,
    SygetGroupe,
    SygetModule,
    SygetSeance,
    SygetSpecialite,
    SygetTypeFormation,
    SyncOutboxEvent,
)

User = get_user_model()


class SygetInjsLmdTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="syget_tester",
            email="syget@injs.ci",
            password="Password123!",
        )
        self.client = APIClient()
        self.client.force_authenticate(user=self.user)

        self.spec = SygetSpecialite.objects.create(code="EPS", libelle="Éducation Physique")
        self.type_f = SygetTypeFormation.objects.create(code="INIT", libelle="Formation Initiale")
        self.module = SygetModule.objects.create(titre="Anatomie", specialite=self.spec)
        self.formation = SygetFormation.objects.create(
            intitule="Licence STAPS L1",
            type_formation=self.type_f,
            vague="V1",
            date_debut=datetime.date(2026, 10, 1),
            date_fin=datetime.date(2027, 6, 30),
        )
        self.groupe = SygetGroupe.objects.create(formation=self.formation, nom="G1")
        self.seance = SygetSeance.objects.create(
            groupe=self.groupe,
            module=self.module,
            site_nom="INJS Marcory",
            batiment_nom="Bloc A",
            salle_nom="Amphi 1",
            formateur_nom="Kouassi",
            formateur_prenom="Jean",
            date=datetime.date(2026, 12, 10),
            heure_debut=datetime.time(8, 0),
            heure_fin=datetime.time(10, 0),
            duree_minutes=120,
        )

    def test_syget_crud_and_publish_and_pointage_flow(self):
        # 1. Liste formations SYGET
        resp = self.client.get("/api/syget/formations/")
        self.assertEqual(resp.status_code, 200)

        # 2. Publication séance -> 201, version 1, outbox SEANCE_PUBLIEE
        pub = self.client.post(f"/api/syget/seances/{self.seance.pk}/publier/")
        self.assertEqual(pub.status_code, 201)
        data = pub.json()
        seance_uuid = data["seance_uuid"]
        self.assertEqual(data["version"], 1)
        self.assertEqual(data["statut"], "PUBLIEE")
        self.assertEqual(SyncOutboxEvent.objects.filter(event_type="SEANCE_PUBLIEE").count(), 1)

        # 3. Liste & détail via /api/interop/seances/
        inter_list = self.client.get("/api/interop/seances/")
        self.assertEqual(inter_list.status_code, 200)
        self.assertEqual(inter_list.json()["count"], 1)

        inter_detail = self.client.get(f"/api/interop/seances/{seance_uuid}/")
        self.assertEqual(inter_detail.status_code, 200)
        self.assertEqual(inter_detail.json()["salle"]["salle_nom"], "Amphi 1")

        # 4. Callback pointage DEJA_POINTEE -> verrouille la séance
        pt = self.client.post(
            f"/api/interop/seances/{seance_uuid}/notifier-pointage/",
            {"etat_pointage": "DEJA_POINTEE", "nb_pointages": 15},
            format="json",
        )
        self.assertEqual(pt.status_code, 200)
        self.assertTrue(pt.json()["verrouillee"])

        # 5. Dépublication refusée (409 SEANCE_VERROUILLEE)
        depub = self.client.post(
            f"/api/interop/seances/{seance_uuid}/depublier/",
            {"motif": "Test"},
            format="json",
        )
        self.assertEqual(depub.status_code, 409)
        self.assertEqual(depub.json()["code"], "SEANCE_VERROUILLEE")

        # 6. Outbox pull & acquittement
        evs = self.client.get("/api/interop/evenements/").json()["evenements"]
        self.assertEqual(len(evs), 1)
        ack = self.client.post(f"/api/interop/evenements/{evs[0]['event_uuid']}/acquitter/")
        self.assertEqual(ack.status_code, 200)
        self.assertTrue(ack.json()["consomme_par_pull"])

    def test_generer_planning_evite_conflits_et_mode_simulation(self):
        # self.seance occupe déjà le 2026-12-10 08:00-10:00 (jeudi) en Amphi 1
        # 1. Mode simulation (dry_run=True) : ne crée aucune séance en base
        sim = self.client.post(
            f"/api/syget/groupes/{self.groupe.pk}/generer-planning/",
            {
                "module": self.module.pk,
                "date_debut": "2026-12-10",
                "heure_debut": "08:00",
                "heure_fin": "10:00",
                "nb_seances": 3,
                "salle_nom": "Amphi 1",
                "dry_run": True,
            },
            format="json",
        )
        self.assertEqual(sim.status_code, 200)
        body = sim.json()
        self.assertTrue(body["dry_run"])
        self.assertEqual(body["nb_planifiees"], 3)
        self.assertEqual(body["nb_conflits_evites"], 1)  # 2026-12-10 sauté !
        self.assertEqual(SygetSeance.objects.count(), 1)

        # 2. Génération réelle (dry_run=False) : crée 3 séances sans conflit
        real = self.client.post(
            f"/api/syget/groupes/{self.groupe.pk}/generer-planning/",
            {
                "module": self.module.pk,
                "date_debut": "2026-12-10",
                "heure_debut": "08:00",
                "heure_fin": "10:00",
                "nb_seances": 3,
                "salle_nom": "Amphi 1",
                "dry_run": False,
            },
            format="json",
        )
        self.assertEqual(real.status_code, 201)
        self.assertEqual(SygetSeance.objects.count(), 4)

        # 3. Audit des conflits : 0 conflit détecté
        conflits = self.client.get("/api/syget/seances/conflits/")
        self.assertEqual(conflits.status_code, 200)
        self.assertEqual(conflits.json()["count"], 0)


class SygetProxySsoTests(TestCase):
    """SSO sans fenêtre de connexion : le proxy transmet l'utilisateur INJS LMD."""

    def setUp(self):
        self.factory = RequestFactory()
        self.user = User.objects.create_user(username="kouassi", password="Password123!")

    def test_utilisateur_authentifie_prioritaire(self):
        req = self.factory.get("/syget-app/accueil/?injs_user=autre")
        req.user = self.user
        self.assertEqual(_sso_username(req), "kouassi")

    def test_parametre_injs_user_relaye(self):
        req = self.factory.get("/syget-app/accueil/?injs_user=kouassi")
        req.user = User.objects.create_user(username="anon", is_active=False)
        # Anonyme (non authentifié) : le paramètre du hub est relayé.
        from django.contrib.auth.models import AnonymousUser

        req.user = AnonymousUser()
        self.assertEqual(_sso_username(req), "kouassi")

    def test_repli_admin_par_defaut(self):
        from django.contrib.auth.models import AnonymousUser

        req = self.factory.get("/syget-app/accueil/")
        req.user = AnonymousUser()
        self.assertEqual(_sso_username(req), "admin")

    def test_parametre_malveillant_ignore(self):
        from django.contrib.auth.models import AnonymousUser

        req = self.factory.get("/syget-app/accueil/?injs_user=../../etc")
        req.user = AnonymousUser()
        self.assertEqual(_sso_username(req), "admin")

    def test_parametres_internes_retires_de_la_requete(self):
        self.assertEqual(_strip_sso_params("injs_user=kouassi&tab=1"), "tab=1")
        self.assertEqual(_strip_sso_params("tab=1&injs_user=kouassi"), "tab=1")
        self.assertEqual(_strip_sso_params("render_page=2&tab=1"), "tab=1")
        self.assertEqual(_strip_sso_params("injs_user=kouassi"), "")

    def test_aucune_navbar_dans_les_fenetres_embarquees(self):
        """Les fenêtres SYGET ne montrent aucune barre de navigation."""
        for selecteur in (
            ".app-sidebar",
            ".main-topbar",
            ".mobile-topbar",
            ".topbar-title",
            ".sidebar-footer",
            ".brand",
            "#nav-sidebar",
            "#toggle-nav-sidebar",
            # Chrome de l'administration Django embarquée.
            "#header",
            "#header-inner",
            "#branding",
            "#user-tools",
            ".breadcrumbs",
        ):
            self.assertIn(selecteur, _EMBED_HIDE_NAV_CSS, selecteur)
        self.assertIn("display: none !important", _EMBED_HIDE_NAV_CSS)

    def test_csrf_en_tete_relaye_vers_syget(self):
        """Les écritures doivent passer : l'en-tête X-CSRFToken est relayé."""
        req = self.factory.post(
            "/syget-app/api/interop/outbox/livrer/",
            data="{}",
            content_type="application/json",
            HTTP_X_CSRFTOKEN="jeton-entete",
        )
        self.assertEqual(_csrf_relaye(req, "sessionid=abc"), "jeton-entete")

    def test_csrf_deduit_du_cookie_si_aucun_en_tete(self):
        req = self.factory.post(
            "/syget-app/api/interop/outbox/livrer/",
            data="{}",
            content_type="application/json",
        )
        self.assertEqual(
            _csrf_relaye(req, "csrftoken=jeton-cookie; sessionid=abc"),
            "jeton-cookie",
        )

    def test_csrf_vide_sans_jeton(self):
        req = self.factory.get("/syget-app/accueil/")
        self.assertEqual(_csrf_relaye(req, "sessionid=abc"), "")
