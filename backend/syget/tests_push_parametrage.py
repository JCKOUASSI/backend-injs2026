"""Poussée des référentiels du Tableau de bord vers le Paramétrage SYGET.

Vérifie le contrat `docs/liaisons-referentiels-syget.md` côté INJS LMD :
les huit liaisons déclarées par le registre sont collectées depuis les mêmes
modèles que le Tableau de bord, puis poussées vers SYGET
(`POST /api/interop/parametrage/referentiels/`) avec le SSO interne ; l'échec
distant ne remonte jamais comme une exception.
"""

import json

from django.test import TestCase
from rest_framework import status
from rest_framework.test import APIClient

from referentiels.registre import REGISTRE
from scolarite.models import Niveau, Semestre, TypeFormation
from syget.push_parametrage import (
    CHEMIN_PARAMETRAGE_REFERENTIELS,
    SLUGS_LIES,
    collecter_payload_parametrage,
    etat_liaisons_parametrage,
    pousser_parametrage_vers_syget,
)

from referentiels.tests.test_refonte import make_user


class TransportFictif:
    """Transport enregistrant les appels ; réponses programmables."""

    def __init__(self, statut=200, corps=None, leve=None):
        self.appels = []
        self.statut = statut
        self.corps = corps if corps is not None else {"synthese": {"cree": 1}, "sections": []}
        self.leve = leve

    def __call__(self, methode, url, entetes, corps):
        self.appels.append({"methode": methode, "url": url, "entetes": entetes, "corps": corps})
        if self.leve:
            raise self.leve
        if methode == "GET" and url.endswith("/accueil/"):
            # `_cookies_depuis_entetes` lit un dictionnaire d'en-têtes (les
            # cookies SYGET sont Secure, donc relevés puis rejoués à la main).
            entetes_reponse = {
                "Set-Cookie": [
                    "csrftoken=jeton-csrf; Secure; SameSite=Lax",
                    "sessionid=id-session; Secure; HttpOnly; SameSite=Lax",
                ]
            }
            return 200, entetes_reponse, b""
        return self.statut, [], json.dumps(self.corps).encode("utf-8")

    @property
    def post(self):
        return next(appel for appel in self.appels if appel["methode"] == "POST")

    def payload(self):
        return json.loads(self.post["corps"].decode("utf-8"))


class TestContratLiaisons(TestCase):
    def test_les_slugs_pousses_sont_ceux_du_registre(self):
        attendus = {slug for slug, entree in REGISTRE.items() if entree.get("liaison_syget")}
        self.assertEqual(set(SLUGS_LIES), attendus)
        self.assertEqual(len(SLUGS_LIES), 8)

    def test_chaque_liaison_porte_sa_section_et_son_ancre(self):
        payload = collecter_payload_parametrage()
        for slug, liaison in payload["liaisons"].items():
            self.assertEqual(liaison["section"], REGISTRE[slug]["liaison_syget"]["section"])
            self.assertEqual(liaison["ancre"], REGISTRE[slug]["liaison_syget"]["ancre"])
            self.assertIsInstance(liaison["items"], list)

    def test_les_lieux_pedagogiques_portent_batiments_et_salles(self):
        payload = collecter_payload_parametrage()
        lieux = [
            slug for slug, liaison in payload["liaisons"].items()
            if liaison["section"] == "Lieux pédagogiques"
        ]
        self.assertEqual(set(lieux), {"batiments", "salles"})


class TestCollecte(TestCase):
    def test_les_valeurs_du_tableau_de_bord_sont_collectees(self):
        TypeFormation.objects.create(code='LICENCE', libelle='Licence')
        niveau = Niveau.objects.create(code='L1', libelle='Licence 1', cycle='LICENCE', ordre=1, credits_requis=60)
        Semestre.objects.create(niveau=niveau, numero=1, libelle='S1')

        payload = collecter_payload_parametrage()
        par_slug = payload["liaisons"]

        self.assertIn(
            'LICENCE',
            [item['code'] for item in par_slug['types-formation']['items']],
        )
        niveau_pousse = next(
            item for item in par_slug['niveaux']['items'] if item['code'] == 'L1'
        )
        self.assertEqual((niveau_pousse['cycle'], niveau_pousse['ordre'], niveau_pousse['credits']),
                         ('LICENCE', 1, 60))
        semestre_pousse = next(
            item for item in par_slug['semestres']['items'] if item['numero'] == 1
        )
        self.assertEqual(semestre_pousse['code'], 'S1')
        self.assertEqual(semestre_pousse['niveau_code'], 'L1')

    def test_collecte_partielle(self):
        payload = collecter_payload_parametrage(slugs=['vagues'])
        self.assertEqual(list(payload['liaisons']), ['vagues'])


class TestPoussee(TestCase):
    def test_poussee_poste_le_payload_avec_sso_et_csrf(self):
        transport = TransportFictif(
            corps={
                "synthese": {"cree": 5, "mis_a_jour": 1, "inchanges": 2, "ignores": 0,
                             "sections_traitees": 8},
                "sections": [{"slug": "vagues", "section": "Vagues", "ancre": "vagues",
                              "recus": 3, "cree": 3, "mis_a_jour": 0, "inchanges": 0,
                              "ignores": 0, "total_apres": 3}],
            }
        )

        resultat = pousser_parametrage_vers_syget(transport=transport, utilisateur="admin")

        self.assertTrue(resultat["ok"])
        self.assertEqual(resultat["synthese"]["cree"], 5)
        self.assertTrue(transport.post["url"].endswith(CHEMIN_PARAMETRAGE_REFERENTIELS))
        self.assertEqual(transport.post["entetes"]["X-INJS-LMD-USER"], "admin")
        self.assertEqual(transport.post["entetes"]["X-CSRFToken"], "jeton-csrf")
        self.assertEqual(transport.post["entetes"]["Content-Type"], "application/json")
        self.assertEqual(len(transport.payload()["liaisons"]), 8)
        self.assertEqual(
            resultat["valeurs_collectees"]["vagues"],
            len(transport.payload()["liaisons"]["vagues"]["items"]),
        )

    def test_syget_injoignable_ne_leve_pas(self):
        transport = TransportFictif(leve=OSError("connexion refusée"))
        resultat = pousser_parametrage_vers_syget(transport=transport)
        self.assertFalse(resultat["ok"])
        self.assertIn("injoignable", resultat["detail"])

    def test_refus_distant_remonte_le_statut(self):
        transport = TransportFictif(statut=500, corps={"detail": "Erreur SYGET"})
        resultat = pousser_parametrage_vers_syget(transport=transport)
        self.assertFalse(resultat["ok"])
        self.assertEqual(resultat["statut_http"], 500)
        self.assertEqual(resultat["detail"], "Erreur SYGET")

    def test_lecture_de_l_etat_distant(self):
        transport = TransportFictif(
            corps={"sections": [{"slug": "vagues", "total": 8, "traces_referentiel": 3}],
                   "synthese": {"total": 643, "traces_referentiel": 406}}
        )
        etat = etat_liaisons_parametrage(transport=transport)
        self.assertTrue(etat["ok"])
        self.assertEqual(etat["synthese"]["traces_referentiel"], 406)


class TestApiParametrageSync(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.admin = make_user('admin_parametrage', role='ADMIN')
        self.client.force_authenticate(self.admin)

    def test_post_relaye_le_bilan_de_syget(self):
        from unittest.mock import patch

        with patch(
            'syget.views.pousser_parametrage_vers_syget',
            return_value={'ok': True, 'synthese': {'cree': 4, 'sections_traitees': 8}, 'sections': []},
        ) as pousse:
            reponse = self.client.post('/api/syget/parametrage/sync/', {}, format='json')

        self.assertEqual(reponse.status_code, status.HTTP_200_OK)
        self.assertEqual(reponse.json()['status'], 'ok')
        self.assertEqual(reponse.json()['synthese']['cree'], 4)
        self.assertEqual(pousse.call_args.kwargs['utilisateur'], 'admin_parametrage')

    def test_post_repartit_une_erreur_amont_en_502(self):
        from unittest.mock import patch

        with patch(
            'syget.views.pousser_parametrage_vers_syget',
            return_value={'ok': False, 'detail': 'SYGET injoignable (URLError).'},
        ):
            reponse = self.client.post('/api/syget/parametrage/sync/', {}, format='json')

        self.assertEqual(reponse.status_code, status.HTTP_502_BAD_GATEWAY)
        self.assertEqual(reponse.json()['status'], 'erreur')
        self.assertIn('injoignable', reponse.json()['detail'])

    def test_post_refuse_des_slugs_mal_formes(self):
        reponse = self.client.post('/api/syget/parametrage/sync/', {'slugs': 'vagues'}, format='json')
        self.assertEqual(reponse.status_code, status.HTTP_400_BAD_REQUEST)

    def test_get_expose_les_liaisons_attendues(self):
        from unittest.mock import patch

        with patch(
            'syget.views.etat_liaisons_parametrage',
            return_value={'ok': True, 'sections': [], 'synthese': {'total': 0}},
        ):
            reponse = self.client.get('/api/syget/parametrage/sync/')

        self.assertEqual(reponse.status_code, status.HTTP_200_OK)
        slugs = [liaison['slug'] for liaison in reponse.json()['liaisons_attendues']]
        self.assertEqual(set(slugs), set(SLUGS_LIES))
        for liaison in reponse.json()['liaisons_attendues']:
            self.assertIn('section', liaison)
            self.assertIn('ancre', liaison)

    def test_role_sans_droit_de_gestion_ne_peut_pas_alimenter(self):
        utilisateur = make_user('encadrant_sans_droit', role='ENCADRANT')
        self.client.force_authenticate(utilisateur)
        reponse = self.client.post('/api/syget/parametrage/sync/', {}, format='json')
        self.assertEqual(reponse.status_code, status.HTTP_403_FORBIDDEN)

    def test_anonyme_refuse(self):
        self.client.force_authenticate(None)
        reponse = self.client.post('/api/syget/parametrage/sync/', {}, format='json')
        self.assertEqual(reponse.status_code, status.HTTP_401_UNAUTHORIZED)
