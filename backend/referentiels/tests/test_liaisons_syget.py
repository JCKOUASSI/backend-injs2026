"""Liaisons déclaratives Référentiels ↔ Paramétrage du hub SYGET.

Le registre du Tableau de bord déclare, pour huit entrées, la section du
Paramétrage SYGET qu'elles alimentent (`liaison_syget`) ; l'API du tableau de
bord l'expose telle quelle, et le front affiche le badge « Alimente SYGET ».
Contrat miroir côté SYGET : epdtinjs/apps/parametrage (pills « Source ») et
docs/liaisons-referentiels-syget.md.
"""
from django.test import TestCase
from rest_framework.test import APIClient

from referentiels.registre import REGISTRE

from .test_refonte import make_user

CONTRAT = {
    'types-formation': ('Types de formation', 'types-formation'),
    'modules-officiels': ('Modules', 'modules'),
    'niveaux': ('Niveaux académiques', 'niveaux-academiques'),
    'semestres': ('Semestres', 'semestres'),
    'volumes-modules': ('Volume horaire', 'volumes'),
    'vagues': ('Vagues', 'vagues'),
    'batiments': ('Lieux pédagogiques', 'lieux-pedagogiques'),
    'salles': ('Lieux pédagogiques', 'lieux-pedagogiques'),
}


class TestLiaisonsSygetRegistre(TestCase):
    def test_le_registre_declare_les_huit_liaisons(self):
        for slug, (section, ancre) in CONTRAT.items():
            self.assertEqual(
                REGISTRE[slug].get('liaison_syget'),
                {'section': section, 'ancre': ancre},
                f'liaison manquante ou erronée pour {slug}',
            )

    def test_api_tableau_de_bord_expose_les_liaisons(self):
        client = APIClient()
        client.force_authenticate(make_user('admin_liaisons', role='ADMIN'))
        reponse = client.get('/api/referentiels/tableau-de-bord/')
        self.assertEqual(reponse.status_code, 200)
        par_slug = {
            entree['slug']: entree
            for categorie in reponse.json()['categories']
            for entree in categorie['entrees']
        }
        for slug, (section, ancre) in CONTRAT.items():
            self.assertEqual(
                par_slug[slug].get('liaison_syget'),
                {'section': section, 'ancre': ancre},
                f'API muette sur la liaison de {slug}',
            )
