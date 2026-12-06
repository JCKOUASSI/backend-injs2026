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


class TestFenetreParametrageSectionsEmpilees:
    """Capture de référence utilisateur (2026-12-06) : TOUTES les sections
    empilées, sans barre d'onglets — titre « Paramétrage & référentiels »."""

    def test_toutes_les_sections_visibles_sans_onglets(self, client_staff):
        reponse = client_staff.get(reverse("parametrage:index"))
        assert reponse.status_code == 200
        corps = reponse.content.decode()
        assert "Paramétrage &amp; référentiels" in corps
        assert "barre-onglets-parametrage" not in corps
        assert "data-onglet" not in corps
        # Statistiques + toutes les sections de la capture, dans l'ordre.
        for marqueur in (
            "Types de formation",
            ">Modules<",
            "Vagues",
            "Lieux pédagogiques",
            "Jours fériés exclus du planning",
            "Paramètres de planification par formation",
            "Valeurs par défaut",
        ):
            assert marqueur in corps
        positions = [
            corps.index('id="types-formation"'),
            corps.index('id="modules"'),
            corps.index('id="lieux-pedagogiques"'),
            corps.index('id="parametres-formation"'),
            corps.index('id="parametres-defaut"'),
        ]
        assert positions == sorted(positions)

    def test_ancres_de_sections_conservees(self, client_staff):
        corps = client_staff.get(reverse("parametrage:index")).content.decode()
        for ancre in ("types-formation", "modules", "lieux-pedagogiques",
                      "parametres-formation", "parametres-defaut",
                      "niveaux-academiques", "vagues", "semestres", "volumes"):
            assert f'id="{ancre}"' in corps

    def test_pills_de_provenance_referentiels(self, client_staff):
        """Chaque section sourcée affiche son lien vers le Tableau de bord
        du hub Référentiels INJS LMD (contrat docs/liaisons-referentiels-syget.md)."""
        corps = client_staff.get(reverse("parametrage:index")).content.decode()
        for libelle in ("Types de formation", "Modules", "Volume horaire",
                        "Niveaux", "Semestres", "Vagues", "Bâtiments", "Salles"):
            assert f"Source : Référentiels › Tableau de bord › {libelle}" in corps
        assert corps.count('class="liaison-ref-pill"') == 8


class TestTextesVisiblesFenetresSyget:
    """Demande utilisateur : aucune zone sans texte visible dans les fenêtres
    du hub SYGET — colonnes d'actions, boutons d'action, cellules vides."""

    def test_aucun_th_vide_ni_bouton_icone_seul(self, client_staff):
        for url in ("parametrage:index", "auditeurs:list", "formations:list",
                    "injs_lmd:referentiel_dashboard"):
            corps = client_staff.get(reverse(url)).content.decode()
            assert "<th></th>" not in corps, url
            assert 'class="btn-close"' not in corps or 'aria-label="Fermer"' in corps, url

    def test_boutons_action_portent_un_mot_visible(self, client_staff):
        corps = client_staff.get(reverse("parametrage:index")).content.decode()
        assert "<i class=\"bi bi-pencil\"></i> Modifier" in corps
        assert "<i class=\"bi bi-trash\"></i> Supprimer" in corps
        # cellule de matrice modules × types sans association : tiret visible
        assert "badge-vide-fallback" in corps
        aud = client_staff.get(reverse("auditeurs:list")).content.decode()
        assert "Rechercher" in aud and "<th>Actions</th>" in aud
