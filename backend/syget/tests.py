import datetime
import json
import os
import uuid
from unittest import mock

from django.contrib.auth import get_user_model
from django.test import RequestFactory, TestCase
from rest_framework.test import APIClient

from syget.inbound import (
    _signature_webhook,
    ingester_evenement_syget,
    lister_seances_syget_distantes,
    notifier_pointage_vers_syget,
    tirer_evenements_syget,
)
from syget.presences_bridge import (
    lister_seances_publiees_pour_presences,
    notifier_pointage_depuis_affectation,
)
from syget.proxy_views import (
    _csrf_relaye,
    _sso_username,
    _strip_sso_params,
)

from syget.models import (
    SeancePublicationRegistry,
    SygetFormation,
    SygetGroupe,
    SygetInboundEvent,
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

    def test_fenetres_embarquees_sans_nav_bar_admin(self):
        """Fenêtres SYGET sans nav bar : le proxy masque le chrome de l'admin
        Django embarqué (Unfold, hors base.html) ; le chrome des pages SYGET
        est retiré côté epdtinjs (mode fenêtre embarquée, base.html)."""
        from syget.proxy_views import _rewrite_html

        sorti = _rewrite_html(
            b'<html><head></head><body><div id="header-inner"></div></body></html>'
        ).decode()
        self.assertIn('#header-inner', sorti)
        self.assertIn('display: none !important', sorti)
        # Le contenu de la fenêtre n'est pas altéré, seulement l'en-tête admin.
        self.assertIn('<div id="header-inner"></div>', sorti)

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


def _payload_seance_distante(seance_uuid=None, date="2026-12-10", motif=""):
    """Charge utile d'un événement SYGET (epdtinjs), telle que poussée/relue."""
    return {
        "source": "SYGET-INJS",
        "schema_version": 1,
        "seance_uuid": str(seance_uuid or uuid.uuid4()),
        "version": 1,
        "statut": "PUBLIEE",
        "contexte_academique": {
            "formation": {"syget_id": 3, "intitule": "Licence STAPS L1"},
            "module": {"syget_id": 9, "titre": "Anatomie"},
        },
        "programmation": {
            "date": date,
            "heure_debut": "08:00",
            "heure_fin": "10:00",
            "duree_minutes": 120,
            "type_seance": "CM",
        },
        "enseignant": {"nom": "Kouassi", "prenom": "Jean", "numero_badge": "B-123"},
        "groupes": [{"syget_groupe_id": 7, "nom": "G1", "type_groupe": "TD"}],
        "salle": {"site_nom": "INJS Marcory", "batiment_nom": "Bloc A", "salle_nom": "Amphi 1"},
        "attendus": {"effectif": 2, "liste": [], "endpoint": "/api/interop/seances/x/etudiants-attendus/"},
        "annulation": {"annulee": bool(motif), "motif": motif},
    }


class SygetSensRetourTests(TestCase):
    """Sens retour SYGET (epdtinjs) → INJS LMD : webhook signé + flux pull."""

    SECRET = "secret-test-syget-webhook"

    # -------------------------------------------------------------- webhook push

    def test_webhook_signature_valide_integre_evenement(self):
        payload = _payload_seance_distante()
        corps = json.dumps(payload, sort_keys=True, ensure_ascii=False).encode("utf-8")
        with mock.patch.dict(os.environ, {"SYGET_WEBHOOK_SECRET": self.SECRET}):
            reponse = self.client.post(
                "/api/interop/webhook/syget/",
                data=corps,
                content_type="application/json",
                HTTP_X_SYGET_SIGNATURE=_signature_webhook(corps, self.SECRET),
                HTTP_X_SYGET_EVENT_TYPE="SEANCE_PUBLIEE",
                HTTP_X_IDEMPOTENCY_KEY="syget:cle-push-1",
            )
        self.assertEqual(reponse.status_code, 200, reponse.content)
        self.assertEqual(reponse.json()["statut"], SygetInboundEvent.Statut.INTEGRE)
        evt = SygetInboundEvent.objects.get(idempotency_key="syget:cle-push-1")
        self.assertEqual(evt.canal, SygetInboundEvent.Canal.PUSH)
        self.assertEqual(str(evt.seance_uuid), payload["seance_uuid"])

    def test_webhook_signature_invalide_refusee(self):
        corps = json.dumps(_payload_seance_distante()).encode("utf-8")
        with mock.patch.dict(os.environ, {"SYGET_WEBHOOK_SECRET": self.SECRET}):
            reponse = self.client.post(
                "/api/interop/webhook/syget/",
                data=corps,
                content_type="application/json",
                HTTP_X_SYGET_SIGNATURE="sha256=" + "0" * 64,
                HTTP_X_SYGET_EVENT_TYPE="SEANCE_PUBLIEE",
                HTTP_X_IDEMPOTENCY_KEY="syget:cle-push-2",
            )
        self.assertEqual(reponse.status_code, 403)
        self.assertFalse(SygetInboundEvent.objects.exists())

    def test_webhook_sans_secret_est_desactive(self):
        corps = json.dumps(_payload_seance_distante()).encode("utf-8")
        with mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop("SYGET_WEBHOOK_SECRET", None)
            reponse = self.client.post(
                "/api/interop/webhook/syget/",
                data=corps,
                content_type="application/json",
                HTTP_X_SYGET_SIGNATURE=_signature_webhook(corps, "peu-importe"),
                HTTP_X_SYGET_EVENT_TYPE="SEANCE_PUBLIEE",
                HTTP_X_IDEMPOTENCY_KEY="syget:cle-push-3",
            )
        self.assertEqual(reponse.status_code, 503)
        self.assertFalse(SygetInboundEvent.objects.exists())

    def test_webhook_sans_cle_idempotence_refuse(self):
        corps = json.dumps(_payload_seance_distante()).encode("utf-8")
        with mock.patch.dict(os.environ, {"SYGET_WEBHOOK_SECRET": self.SECRET}):
            reponse = self.client.post(
                "/api/interop/webhook/syget/",
                data=corps,
                content_type="application/json",
                HTTP_X_SYGET_SIGNATURE=_signature_webhook(corps, self.SECRET),
                HTTP_X_SYGET_EVENT_TYPE="SEANCE_PUBLIEE",
            )
        self.assertEqual(reponse.status_code, 400)

    def test_webhook_doublon_ignore_sans_double_effet(self):
        payload = _payload_seance_distante()
        corps = json.dumps(payload, sort_keys=True, ensure_ascii=False).encode("utf-8")
        entetes = {
            "HTTP_X_SYGET_SIGNATURE": _signature_webhook(corps, self.SECRET),
            "HTTP_X_SYGET_EVENT_TYPE": "SEANCE_PUBLIEE",
            "HTTP_X_IDEMPOTENCY_KEY": "syget:cle-push-4",
        }
        with mock.patch.dict(os.environ, {"SYGET_WEBHOOK_SECRET": self.SECRET}):
            premiere = self.client.post(
                "/api/interop/webhook/syget/", data=corps, content_type="application/json", **entetes
            )
            seconde = self.client.post(
                "/api/interop/webhook/syget/", data=corps, content_type="application/json", **entetes
            )
        self.assertEqual(premiere.json()["statut"], SygetInboundEvent.Statut.INTEGRE)
        self.assertTrue(seconde.json()["doublon"])
        self.assertEqual(SygetInboundEvent.objects.count(), 1)

    # ------------------------------------------------------------------ flux pull

    def test_pull_integre_puis_acquitte_avec_csrf(self):
        evenement = {
            "id": 5,
            "event_uuid": str(uuid.uuid4()),
            "idempotency_key": "syget:pull-5",
            "event_type": "SEANCE_PUBLIEE",
            "seance_uuid": str(uuid.uuid4()),
            "seance_version": 1,
            "payload": _payload_seance_distante(),
        }
        evenement["payload"]["seance_uuid"] = evenement["seance_uuid"]
        appels = []

        def transport(methode, url, entetes, corps=None):
            appels.append((methode, url, dict(entetes)))
            if methode == "GET" and "evenements/" in url and "acquitter" not in url:
                return (
                    200,
                    {"Set-Cookie": ["csrftoken=jeton-csrf; Path=/", "sessionid=sess-1; Path=/"]},
                    json.dumps({"count": 1, "evenements": [evenement]}).encode("utf-8"),
                )
            return 200, {}, json.dumps({"id": 5, "status": "acquitte"}).encode("utf-8")

        bilan = tirer_evenements_syget(
            base_url="http://127.0.0.1:8001", utilisateur="admin", transport=transport
        )
        self.assertEqual(bilan["erreur"], "")
        self.assertEqual((bilan["lus"], bilan["integres"], bilan["acquittes"]), (1, 1, 1))
        self.assertEqual(bilan["curseur"], 5)
        self.assertEqual(SygetInboundEvent.objects.get(idempotency_key="syget:pull-5").canal, "PULL")

        acquittements = [a for a in appels if a[0] == "POST"]
        self.assertEqual(len(acquittements), 1)
        self.assertIn("/api/interop/evenements/5/acquitter/", acquittements[0][1])
        self.assertEqual(acquittements[0][2]["X-CSRFToken"], "jeton-csrf")
        self.assertEqual(acquittements[0][2]["X-INJS-LMD-USER"], "admin")

    def test_pull_ouvre_une_session_si_aucun_csrf_dans_le_flux(self):
        evenement = {
            "id": 9,
            "idempotency_key": "syget:pull-9",
            "event_type": "SEANCE_PUBLIEE",
            "seance_version": 1,
            "payload": _payload_seance_distante(),
        }
        urls = []

        def transport(methode, url, entetes, corps=None):
            urls.append(url)
            if url.endswith("/accueil/"):
                return 200, {"Set-Cookie": ["csrftoken=jeton-page; Path=/"]}, b"<html></html>"
            if methode == "GET":
                return 200, {}, json.dumps({"count": 1, "evenements": [evenement]}).encode("utf-8")
            return 200, {}, b"{}"

        bilan = tirer_evenements_syget(
            base_url="http://127.0.0.1:8001", utilisateur="admin", transport=transport
        )
        self.assertEqual(bilan["acquittes"], 1)
        self.assertTrue(any(u.endswith("/accueil/") for u in urls))

    def test_pull_tolerant_si_syget_injoignable(self):
        def transport(methode, url, entetes, corps=None):
            return 502, {}, b""

        bilan = tirer_evenements_syget(
            base_url="http://127.0.0.1:8001", utilisateur="admin", transport=transport
        )
        self.assertIn("indisponible", bilan["erreur"])
        self.assertEqual(bilan["integres"], 0)

    def test_pull_quarantaine_syget_suspends_le_flux(self):
        def transport(methode, url, entetes, corps=None):
            return (
                200,
                {},
                json.dumps(
                    {"count": 0, "evenements": [], "barriere_quarantaine": {"evenement_id": 3}}
                ).encode("utf-8"),
            )

        bilan = tirer_evenements_syget(
            base_url="http://127.0.0.1:8001", utilisateur="admin", transport=transport
        )
        self.assertIn("quarantaine", bilan["erreur"])

    # ---------------------------------------------------- exposition Présences QR

    def test_seances_distantes_visibles_de_presences_qr(self):
        payload = _payload_seance_distante(date="2026-12-10")
        ingester_evenement_syget(
            event_type="SEANCE_PUBLIEE",
            payload=payload,
            idempotency_key="syget:k-1",
            canal=SygetInboundEvent.Canal.PULL,
            source_event_id=1,
        )
        seances = lister_seances_publiees_pour_presences("2026-12-10")
        self.assertEqual(len(seances), 1)
        self.assertEqual(seances[0]["source"], "SYGET-INJS")
        self.assertEqual(seances[0]["seance_uuid"], payload["seance_uuid"])
        self.assertEqual(lister_seances_publiees_pour_presences("2026-12-11"), [])

        ingester_evenement_syget(
            event_type="SEANCE_ANNULEE",
            payload=_payload_seance_distante(seance_uuid=payload["seance_uuid"], motif="Salle indisponible"),
            idempotency_key="syget:k-2",
            canal=SygetInboundEvent.Canal.PULL,
            source_event_id=2,
        )
        self.assertEqual(lister_seances_syget_distantes(), [])
        self.assertEqual(lister_seances_publiees_pour_presences("2026-12-10"), [])

    def test_cloture_syget_reportee_sur_le_registre_local(self):
        registre = SeancePublicationRegistry.objects.create(
            cle_logique="syget:groupe:1:module:1:seance:1",
            statut=SeancePublicationRegistry.Statut.PUBLIEE,
        )
        resultat = ingester_evenement_syget(
            event_type="SEANCE_CLOTUREE",
            payload=_payload_seance_distante(seance_uuid=registre.seance_uuid),
            idempotency_key="syget:k-cloture",
            canal=SygetInboundEvent.Canal.PUSH,
        )
        self.assertTrue(resultat["registre_local_mis_a_jour"])
        registre.refresh_from_db()
        self.assertEqual(registre.statut, SeancePublicationRegistry.Statut.CLOTUREE)
        self.assertEqual(registre.etat_pointage, SeancePublicationRegistry.EtatPointage.CLOTUREE)
        self.assertTrue(registre.verrouillee)

    def test_registre_verrouille_non_retrograde_par_une_publication(self):
        registre = SeancePublicationRegistry.objects.create(
            cle_logique="syget:groupe:2:module:2:seance:2",
            statut=SeancePublicationRegistry.Statut.PUBLIEE,
            verrouillee=True,
            etat_pointage=SeancePublicationRegistry.EtatPointage.DEJA_POINTEE,
        )
        ingester_evenement_syget(
            event_type="SEANCE_MODIFIEE",
            payload=_payload_seance_distante(seance_uuid=registre.seance_uuid),
            idempotency_key="syget:k-modif",
            canal=SygetInboundEvent.Canal.PUSH,
        )
        registre.refresh_from_db()
        self.assertEqual(registre.statut, SeancePublicationRegistry.Statut.PUBLIEE)
        self.assertTrue(registre.verrouillee)


class SygetNotificationSortanteTests(TestCase):
    """Sens aller HTTP : un pointage INJS LMD doit prévenir l'application SYGET."""

    UUID = "8c60c304-8bfe-41ea-8238-25ae07224a79"

    def _transport(self, journal, statut=200, reponse=None):
        def transport(methode, url, entetes, corps=None):
            journal.append((methode, url, dict(entetes), corps))
            return statut, {"Set-Cookie": ["csrftoken=jeton-sortant; Path=/"]}, (
                reponse if reponse is not None else b'{"seance_uuid": "x", "etat_pointage": "OUVERTE_EN_COURS"}'
            )
        return transport

    def test_notifier_pointage_respecte_le_contrat_syget(self):
        journal = []
        resultat = notifier_pointage_vers_syget(
            self.UUID, "OUVERTE_EN_COURS", 3, base_url="http://127.0.0.1:8001",
            utilisateur="admin", transport=self._transport(journal),
        )
        self.assertTrue(resultat["ok"], resultat)
        self.assertEqual(resultat["statut_http"], 200)

        self.assertEqual([c[0] for c in journal], ["GET", "POST"])
        methode, url, entetes, corps = journal[1]
        self.assertEqual(url, f"http://127.0.0.1:8001/api/interop/seances/{self.UUID}/notifier-pointage/")
        self.assertEqual(json.loads(corps), {"etat_pointage": "OUVERTE_EN_COURS", "nb_pointages": 3})
        self.assertEqual(entetes["X-CSRFToken"], "jeton-sortant")
        self.assertEqual(entetes["X-INJS-LMD-USER"], "admin")
        self.assertIn("csrftoken=jeton-sortant", entetes["Cookie"])
        self.assertEqual(entetes["Origin"], "http://127.0.0.1:8001")

    def test_notifier_pointage_tolerant_si_syget_refuse(self):
        journal = []
        resultat = notifier_pointage_vers_syget(
            self.UUID, "CLOTUREE", 0, base_url="http://127.0.0.1:8001",
            transport=self._transport(journal, statut=404, reponse=b'{"detail": "S\xc3\xa9ance introuvable."}'),
        )
        self.assertFalse(resultat["ok"])
        self.assertEqual(resultat["statut_http"], 404)
        self.assertIn("introuvable", resultat["detail"])

    def test_notifier_pointage_tolerant_si_syget_injoignable(self):
        def transport_en_panne(methode, url, entetes, corps=None):
            raise OSError("connexion refusée")

        resultat = notifier_pointage_vers_syget(
            self.UUID, "DEJA_POINTEE", 2, base_url="http://127.0.0.1:8001",
            transport=transport_en_panne,
        )
        self.assertFalse(resultat["ok"])
        self.assertIn("injoignable", resultat["detail"])

    def test_notifier_pointage_sans_uuid_ne_fait_rien(self):
        resultat = notifier_pointage_vers_syget("", "CLOTUREE", 0)
        self.assertFalse(resultat["ok"])

    def test_pont_presences_notifie_la_seance_syget_distante(self):
        ingester_evenement_syget(
            event_type="SEANCE_PUBLIEE",
            payload=_payload_seance_distante(seance_uuid=self.UUID),
            idempotency_key="syget:pont-1",
            canal=SygetInboundEvent.Canal.PULL,
            source_event_id=42,
        )

        class AffectationMiroir:
            pk = 7
            cle_occurrence_v2 = f"SYGET-{SygetNotificationSortanteTests.UUID}"

        appels = []
        with mock.patch(
            "syget.inbound.notifier_pointage_vers_syget",
            side_effect=lambda *a, **k: appels.append((a, k)) or {"ok": True},
        ):
            resultat = notifier_pointage_depuis_affectation(
                AffectationMiroir(), "OUVERTE_EN_COURS", 5
            )
        self.assertEqual(len(appels), 1)
        self.assertEqual(appels[0][0], (self.UUID, "OUVERTE_EN_COURS", 5))
        self.assertTrue(resultat["ok"])

    def test_pont_presences_ignore_une_cle_sans_seance_syget(self):
        class AffectationLegacy:
            pk = 9
            cle_occurrence_v2 = "EDT-2026-12-05-123"

        with mock.patch("syget.inbound.notifier_pointage_vers_syget") as espion:
            resultat = notifier_pointage_depuis_affectation(AffectationLegacy(), "CLOTUREE", 1)
        espion.assert_not_called()
        self.assertIsNone(resultat)


class SygetPullConfigurationTests(TestCase):
    """Le pull doit fonctionner sans paramètre (réglage par défaut)."""

    def test_pull_sans_base_url_utilise_le_reglage_par_defaut(self):
        journal = []

        def transport(methode, url, entetes, corps=None):
            journal.append(url)
            return 200, {}, b'{"count": 0, "evenements": []}'

        bilan = tirer_evenements_syget(transport=transport)
        self.assertEqual(bilan["erreur"], "")
        self.assertTrue(journal[0].startswith("http://127.0.0.1:8001/api/interop/evenements/"), journal[0])

    def test_pull_sans_base_url_respecte_syget_upstream_url(self):
        journal = []

        def transport(methode, url, entetes, corps=None):
            journal.append(url)
            return 200, {}, b'{"count": 0, "evenements": []}'

        with mock.patch.dict(os.environ, {"SYGET_UPSTREAM_URL": "http://syget.interne:9001/"}):
            tirer_evenements_syget(transport=transport)
        self.assertTrue(journal[0].startswith("http://syget.interne:9001/api/interop/evenements/"), journal[0])


class SygetProxyRewriteTests(TestCase):
    """Réécriture des URL sortantes d'epdtinjs vers le préfixe proxifié."""

    def test_liens_formulaires_ressources_et_htmx_reecrits(self):
        from syget.proxy_views import _rewrite_html

        html = (
            b'<a href="/formations/">x</a>'
            b'<form action="/auditeurs/import/" hx-post="/seances/groupe/1/preview-htmx/"'
            b' hx-get="/seances/audit/"><img src="/static/logo.png"></form>'
        )
        sorti = _rewrite_html(html).decode()
        for attendu in (
            'href="/syget-app/formations/"',
            'action="/syget-app/auditeurs/import/"',
            'hx-post="/syget-app/seances/groupe/1/preview-htmx/"',
            'hx-get="/syget-app/seances/audit/"',
            'src="/syget-app/static/logo.png"',
        ):
            self.assertIn(attendu, sorti)

    def test_url_deja_proxifiee_non_doublee(self):
        from syget.proxy_views import _rewrite_html

        sorti = _rewrite_html(b'<a href="/syget-app/formations/">x</a>').decode()
        self.assertIn('href="/syget-app/formations/"', sorti)
        self.assertNotIn("/syget-app/syget-app/", sorti)


class SygetModeFragmentTests(TestCase):
    """Prototype A1 — mode fragment : transformation de la page SYGET en
    fragment injectable dans le DOM React (intégration native, sans iframe)."""

    PAGE = (
        "<!DOCTYPE html><html><head>"
        "<style>.card { border: 1px; } body { background: #fff; } "
        "@media (max-width: 992px) { .app-shell { padding: 10px; } }</style>"
        "</head><body>"
        '<div class="app-shell"><div class="app-main">'
        '<main class="content-wrap"><h1>Planning</h1>'
        '<form method="post" action="/formations/1/edit/">'
        '<input name="csrfmiddlewaretoken" value="tok"/></form></main></div></div>'
        '<div class="modal fade" id="globalConfirmModal"><div class="modal-dialog">'
        '<div class="modal-content"><div class="modal-body">x</div></div></div></div>'
        '<script src="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/js/bootstrap.bundle.min.js"></script>'
        "<script>flatpickr.localize();</script>"
        "</body></html>"
    )

    def test_fragment_sans_html_ni_chrome(self):
        from syget.proxy_views import _construire_fragment

        frag = _construire_fragment(self.PAGE)
        self.assertNotIn("<!DOCTYPE", frag)
        self.assertNotIn("<html", frag)
        self.assertNotIn("<head>", frag)
        self.assertIn('<div class="syget-fragment">', frag)
        self.assertIn("<h1>Planning</h1>", frag)

    def test_fragment_css_rescope_sous_le_conteneur(self):
        from syget.proxy_views import _scoper_selecteurs_css

        scope = _scoper_selecteurs_css(".card { border: 1px; } body { background: #fff; }")
        self.assertIn(".syget-fragment .card {", scope)
        self.assertIn(".syget-fragment { background: #fff; }", scope)

    def test_fragment_media_query_rescopee(self):
        from syget.proxy_views import _scoper_selecteurs_css

        scope = _scoper_selecteurs_css("@media (max-width: 992px) { .app-shell { padding: 10px; } }")
        self.assertIn("@media (max-width: 992px)", scope)
        self.assertIn(".syget-fragment .app-shell", scope)

    def test_fragment_vendor_retires_scripts_inline_conserves(self):
        from syget.proxy_views import _construire_fragment

        frag = _construire_fragment(self.PAGE)
        self.assertNotIn("bootstrap.bundle.min.js", frag)
        self.assertIn("flatpickr.localize();", frag)

    def test_fragment_modale_confirmation_conservee(self):
        from syget.proxy_views import _construire_fragment

        frag = _construire_fragment(self.PAGE)
        self.assertIn('id="globalConfirmModal"', frag)

    def test_fragment_gestionnaire_exports_conserve(self):
        from syget.proxy_views import _construire_fragment

        frag = _construire_fragment(self.PAGE)
        self.assertIn("syget-export-modal", frag)

    def test_rewrite_sans_le_header_fragment_inchange(self):
        """Additif et réversible : sans mode fragment, page complète intacte."""
        from syget.proxy_views import _rewrite_html

        sorti = _rewrite_html(self.PAGE.encode("utf-8")).decode()
        self.assertIn("<!DOCTYPE", sorti)
        self.assertIn("bootstrap.bundle.min.js", sorti)

    def test_fragment_erreur_403_lisible(self):
        """Une page d'erreur Django n'a pas de <main> : le proxy sert un
        fragment d'erreur explicite (permissions contrôlées côté serveur)."""
        from syget.proxy_views import _rewrite_html

        page_erreur = b"<html><body><h1>403 Forbidden</h1></body></html>"
        frag = _rewrite_html(page_erreur, mode_fragment=True, status=403).decode()
        self.assertIn("alert-danger", frag)
        self.assertIn("HTTP 403", frag)
        self.assertIn("permissions SYGET", frag)

    def test_fragment_200_inchange_par_le_statut(self):
        from syget.proxy_views import _rewrite_html

        frag = _rewrite_html(self.PAGE.encode("utf-8"), mode_fragment=True, status=200).decode()
        self.assertIn("<h1>Planning</h1>", frag)

    def test_urls_du_fragment_prefixees_syget_app(self):
        from syget.proxy_views import _rewrite_html, _construire_fragment

        relu = _rewrite_html(self.PAGE.encode("utf-8"), mode_fragment=True).decode()
        self.assertIn('action="/syget-app/formations/1/edit/"', relu)
        self.assertNotIn('action="/formations/', relu)
