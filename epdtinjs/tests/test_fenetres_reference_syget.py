"""Fenêtres SYGET de référence : rendu attendu par le hub INJS LMD.

Le hub SYGET d'INJS LMD embarque ces pages via le proxy `/syget-app/` ; trois
fenêtres portent un contenu métier précis, vérifié ici :

1. `/admin/` ouvre le **tableau de bord d'administration** (volumétrie réelle +
   accès « Gérer » vers l'admin Django), pas l'index Unfold brut ;
2. `/seances/chevauchements/` affiche le **journal d'audit du planning** dans la
   même fenêtre que le contrôle de non-collision ;
3. `/parametrage/` organise ses sections en **4 onglets** (barre de pills +
   `data-onglet`), y compris pour les ancres historiques `#pane-*`.
"""

from __future__ import annotations

import pytest
from django.contrib.auth import get_user_model
from django.urls import reverse

from apps.seances.models import PlanningAuditLog


@pytest.fixture
def client_staff(client, db):
    user = get_user_model().objects.create_superuser("staff_fenetres", "staff@exemple.test", "testpass123")
    client.force_login(user)
    return client


@pytest.fixture
def client_non_staff(client, db):
    user = get_user_model().objects.create_user("lecteur_fenetres", "lecteur@exemple.test", "testpass123")
    client.force_login(user)
    return client


class TestFenetreAdministration:
    def test_tableau_de_bord_pour_compte_staff(self, client_staff):
        reponse = client_staff.get("/admin/")
        assert reponse.status_code == 200
        corps = reponse.content.decode()
        assert "Administration Backend — Gestion des Rôles RBAC" in corps
        assert "Administration EDT INJS (Django Unfold)" in corps
        # Une ligne par section administrée, chacune avec son accès « Gérer ».
        assert corps.count(">Gérer</a>") == 8
        for url in (
            "/admin/auth/user/",
            "/admin/auth/group/",
            "/admin/auditeurs/auditeur/",
            "/admin/formations/formation/",
            "/admin/formations/formateur/",
            "/admin/groupes/groupe/",
            "/admin/seances/seance/",
            "/admin/parametrage/salle/",
        ):
            assert f'href="{url}"' in corps

    def test_volumetrie_reelle(self, client_staff):
        get_user_model().objects.create_user("compte_supplementaire", "c@exemple.test", "testpass123")
        corps = client_staff.get("/admin/").content.decode()
        assert "2 comptes (compte_supplementaire, staff_fenetres)" in corps

    def test_refuse_pour_compte_non_staff(self, client_non_staff):
        assert client_non_staff.get("/admin/").status_code == 403

    def test_modeles_admin_restent_servis(self, client_staff):
        # Le tableau précède `admin.site.urls` sans l'éclipser.
        assert client_staff.get("/admin/auth/user/").status_code == 200


class TestFenetreChevauchementsEtAudit:
    def test_journal_integre_a_la_fenetre(self, client_staff, db):
        PlanningAuditLog.objects.create(
            actor=get_user_model().objects.get(username="staff_fenetres"),
            action=PlanningAuditLog.Action.EXPORT,
            details={"format_export": "seances", "scope": "formation_zip"},
        )
        reponse = client_staff.get(reverse("seances:chevauchements"))
        assert reponse.status_code == 200
        corps = reponse.content.decode()
        assert "Contrôle de non-collision des salles et formateurs" in corps
        assert "Journal de traçabilité &amp; Audit des opérations de planning" in corps
        assert "Horodatage" in corps and "Détails techniques" in corps
        assert "format_export" in corps

    def test_page_audit_dediee_inchangee(self, client_staff):
        reponse = client_staff.get(reverse("seances:audit_list"))
        assert reponse.status_code == 200
        assert "Audit planning" in reponse.content.decode()


class TestFenetreParametrageOnglets:
    def test_quatre_onglets_et_sections_regroupees(self, client_staff):
        reponse = client_staff.get(reverse("parametrage:index"))
        assert reponse.status_code == 200
        corps = reponse.content.decode()
        for libelle in (
            "1. Paramètres Planning",
            "2. Sites, Bâtiments &amp; Salles",
            "3. Grades, Vagues &amp; Jours fériés",
            "4. Modules &amp; Volumes",
        ):
            assert libelle in corps
        assert corps.count("data-onglet-cible=") == 4
        # Toutes les sections portent un onglet : aucune ne reste orpheline.
        assert corps.count('data-onglet="parametres"') >= 2
        assert corps.count('data-onglet="lieux"') >= 1
        assert corps.count('data-onglet="referentiels"') >= 4
        assert corps.count('data-onglet="modules"') >= 1

    def test_ancres_historiques_supportees_par_le_js(self, client_staff):
        corps = client_staff.get(reverse("parametrage:index")).content.decode()
        for ancre in ("pane-parametres", "pane-lieux", "pane-referentiels", "pane-modules"):
            assert ancre in corps
