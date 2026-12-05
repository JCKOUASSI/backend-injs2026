"""
Vue de la page d'accueil.
Agrège les statistiques globales et les formations récentes.
"""

import datetime

from django.contrib.auth.mixins import LoginRequiredMixin
from django.shortcuts import render
from django.views import View

JOURS_NOMS = ["Lun", "Mar", "Mer", "Jeu", "Ven", "Sam", "Dim"]


def _date_tableau_de_bord() -> datetime.date:
    """Date du tableau de bord : démonstration épinglée sinon date du jour."""
    from django.conf import settings

    brut = (getattr(settings, "SYGET_DEMO_DATE", "") or "").strip()
    if brut:
        try:
            return datetime.date.fromisoformat(brut)
        except ValueError:
            pass
    return datetime.date.today()


_JOURS_FR = [
    "Lundi", "Mardi", "Mercredi", "Jeudi", "Vendredi", "Samedi", "Dimanche",
]
_MOIS_FR = [
    "janvier", "février", "mars", "avril", "mai", "juin",
    "juillet", "août", "septembre", "octobre", "novembre", "décembre",
]


def _libelle_date_tableau_de_bord() -> str:
    """Libellé français identique aux captures : « Mercredi 25 novembre 2026 »."""
    jour = _date_tableau_de_bord()
    return (
        f"{_JOURS_FR[jour.weekday()]} {jour.day} {_MOIS_FR[jour.month - 1]} {jour.year}"
    )


class HomeView(LoginRequiredMixin, View):
    """
    Page d'accueil — tableau de bord.
    Affiche les statistiques globales, les formations récentes
    et les paramètres actifs.
    """

    template_name = "home/index.html"

    def get(self, request):
        """Construit le contexte du tableau de bord."""
        from apps.auditeurs.models import Auditeur
        from apps.parametrage.models import Grade, ParametreGeneral, Vague
        from apps.referentiels.models import Module, TypeFormation
        from apps.seances.models import Seance

        from shared.formations_scope import queryset_formations, queryset_groupes

        nb_formations = queryset_formations(request.user).count()
        nb_auditeurs = Auditeur.objects.count()
        nb_groupes = queryset_groupes(request.user).count()
        nb_seances = Seance.objects.filter(
            groupe__formation_id__in=queryset_formations(request.user).values("pk")
        ).count()

        stats = [
            {
                "label": "Formations",
                "valeur": nb_formations,
                "icon": "bi bi-mortarboard-fill",
                "color": "#3b82f6",
                "sous_texte": None,
            },
            {
                "label": "Auditeurs",
                "valeur": nb_auditeurs,
                "icon": "bi bi-people-fill",
                "color": "#10b981",
                "sous_texte": None,
            },
            {
                "label": "Groupes",
                "valeur": nb_groupes,
                "icon": "bi bi-diagram-3-fill",
                "color": "#8b5cf6",
                "sous_texte": None,
            },
            {
                "label": "Séances planifiées",
                "valeur": nb_seances,
                "icon": "bi bi-calendar-check-fill",
                "color": "#f59e0b",
                "sous_texte": None,
            },
        ]

        formations_recentes = list(
            queryset_formations(request.user).prefetch_related("inscriptions", "groupes").order_by("-created_at")[:6]
        )

        params = ParametreGeneral.get()
        jours_labels = [JOURS_NOMS[j] for j in (params.jours_defaut or [])]

        stats_ref = {
            "nb_types": TypeFormation.objects.count(),
            "nb_modules": Module.objects.count(),
            "nb_grades": Grade.objects.count(),
            "nb_vagues": Vague.objects.count(),
        }

        return render(
            request,
            self.template_name,
            {
                "today": _date_tableau_de_bord(),
                "today_libelle": _libelle_date_tableau_de_bord(),
                "stats": stats,
                "formations_recentes": formations_recentes,
                "params": params,
                "jours_labels": jours_labels,
                "stats_ref": stats_ref,
            },
        )


def custom_404(request, exception=None):
    """Handler pour les pages 404."""
    return render(request, "404.html", status=404)


def csrf_failure_redirect(request, reason=""):
    """
    Si un formulaire de connexion échoue pour jeton CSRF expiré / page ouverte trop longtemps
    (ou cookies tiers bloqués en iframe avant rafraîchissement), redirige proprement en GET
    vers la page courante avec un jeton neuf au lieu d'afficher une erreur brute 403.
    """
    from django.contrib import messages
    from django.shortcuts import redirect

    target = request.get_full_path() or "/login/"
    if not target.startswith("/") or target.startswith("//"):
        target = "/login/"
    try:
        messages.info(request, "La session du formulaire a été actualisée. Veuillez valider à nouveau votre connexion.")
    except Exception:
        pass
    return redirect(target)


class AdministrationDashboardView(LoginRequiredMixin, View):
    """
    Tableau de bord d'administration — fenêtre « Administration » du hub SYGET.

    Page métier (dans la barre latérale SYGET) qui récapitule les sections
    administrées, leur volumétrie réelle et un accès direct (« Gérer ») vers
    chaque modèle de l'admin Django (Unfold). Elle précède `admin.site.urls`
    dans `config/urls.py` : l'URL `/admin/` ouvre ce tableau, les URL de
    modèle (`/admin/<app>/<modele>/`) restent servies par l'admin.
    """

    template_name = "home/administration_dashboard.html"

    def get(self, request):
        """Volumétrie réelle de chaque section administrée."""
        if not request.user.is_staff:
            from django.core.exceptions import PermissionDenied

            raise PermissionDenied("Compte non staff : administration indisponible.")

        from django.contrib.auth import get_user_model
        from django.contrib.auth.models import Group

        from apps.auditeurs.models import Auditeur
        from apps.formations.models import Formation, Formateur
        from apps.groupes.models import Groupe
        from apps.parametrage.models import Grade, Salle
        from apps.referentiels.models import Module
        from apps.seances.models import Seance

        users = list(get_user_model().objects.order_by("username").values_list("username", flat=True))
        nb_roles = Group.objects.count()
        nb_auditeurs = Auditeur.objects.count()
        nb_formations = Formation.objects.count()
        nb_modules = Module.objects.count()
        nb_formateurs = Formateur.objects.count()
        nb_groupes = Groupe.objects.count()
        nb_seances = Seance.objects.count()
        nb_salles = Salle.objects.count()
        nb_grades = Grade.objects.count()

        def comptes(n, singulier, pluriel):
            return f"{n} {singulier if n == 1 else pluriel}"

        sections = [
            {
                "section": "Authentification & Autorisation",
                "modele": "Utilisateurs (Users)",
                "volumetrie": f"{comptes(len(users), 'compte', 'comptes')} ({', '.join(users) or 'aucun'})",
                "url": "/admin/auth/user/",
                "teinte": "primary",
            },
            {
                "section": "Authentification & Autorisation",
                "modele": "Groupes / Rôles RBAC",
                "volumetrie": f"{comptes(nb_roles, 'rôle applicatif configuré', 'rôles applicatifs configurés')}",
                "url": "/admin/auth/group/",
                "teinte": "primary",
            },
            {
                "section": "Auditeurs",
                "modele": "Auditeurs",
                "volumetrie": f"{comptes(nb_auditeurs, 'auditeur enregistré', 'auditeurs enregistrés')}",
                "url": "/admin/auditeurs/auditeur/",
                "teinte": "success",
            },
            {
                "section": "Formations",
                "modele": "Formations & Modules",
                "volumetrie": (
                    f"{comptes(nb_formations, 'formation', 'formations')} • "
                    f"{comptes(nb_modules, 'module', 'modules')}"
                ),
                "url": "/admin/formations/formation/",
                "teinte": "primary",
            },
            {
                "section": "Formations",
                "modele": "Formateurs",
                "volumetrie": f"{comptes(nb_formateurs, 'formateur référencé', 'formateurs référencés')}",
                "url": "/admin/formations/formateur/",
                "teinte": "info",
            },
            {
                "section": "Groupes",
                "modele": "Groupes pédagogiques",
                "volumetrie": f"{comptes(nb_groupes, 'groupe actif', 'groupes actifs')}",
                "url": "/admin/groupes/groupe/",
                "teinte": "info",
            },
            {
                "section": "Séances",
                "modele": "Séances & Audit Planning",
                "volumetrie": f"{comptes(nb_seances, 'séance planifiée', 'séances planifiées')}",
                "url": "/admin/seances/seance/",
                "teinte": "warning",
            },
            {
                "section": "Paramétrage",
                "modele": "Sites, Bâtiments, Salles, Grades",
                "volumetrie": (
                    f"{comptes(nb_salles, 'salle', 'salles')} • {comptes(nb_grades, 'grade', 'grades')}"
                ),
                "url": "/admin/parametrage/salle/",
                "teinte": "primary",
            },
        ]
        return render(request, self.template_name, {"sections": sections})
