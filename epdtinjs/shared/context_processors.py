"""Context processors partagés pour les templates."""

from shared.formations_scope import utilisateur_voit_toutes_les_formations


def perimetre_utilisateur(request):
    """Expose le périmètre gestionnaire pour afficher une bannière d'information."""
    if request.user.is_authenticated and not utilisateur_voit_toutes_les_formations(request.user):
        return {
            "perimetre_gestionnaire_limite": True,
            "perimetre_gestionnaire_message": (
                "Vous ne voyez que les formations dont vous êtes responsable. "
                "La génération de planning tient compte de toutes les séances "
                "(salles et formateurs) pour éviter les collisions."
            ),
        }
    return {"perimetre_gestionnaire_limite": False, "perimetre_gestionnaire_message": ""}


ROLES_EDT = ("ADMIN_EDT", "GESTIONNAIRE_EDT", "DIRECTION_EDT", "RUP_EDT")


def profil_edt(request):
    """Expose le profil RBAC EDT affiché dans la barre de titre (captures)."""
    profil = "ADMIN_EDT"
    user = getattr(request, "user", None)
    if user is not None and getattr(user, "is_authenticated", False):
        groupes = set(user.groups.values_list("name", flat=True))
        choisi = next((r for r in ROLES_EDT if r in groupes), None)
        if choisi:
            profil = choisi
        elif not user.is_staff:
            profil = "LECTURE_EDT"
    return {"profil_edt": profil}


def syget_fenetre_embed(request):
    """Expose ``syget_fenetre_embed`` : True quand la page est servie AU hub
    SYGET d'INJS LMD (requêtes proxifiées ``/syget-app/…``).

    Le proxy INJS LMD signe chaque requête avec l'en-tête SSO
    ``X-INJS-LMD-USER`` ; la navigation (barre latérale + barre de titre) est
    alors portée par le hub, donc la fenêtre SYGET embarquée ne doit afficher
    AUCUNE nav bar. En accès direct (standalone, sans cet en-tête), le chrome
    complet reste affiché.
    """
    return {"syget_fenetre_embed": bool((request.META.get("HTTP_X_INJS_LMD_USER") or "").strip())}
