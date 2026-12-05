"""Middlewares partagés SYGET."""

from __future__ import annotations


class NoStoreHtmlMiddleware:
    """Empêche le navigateur de resservir une page HTML depuis son cache.

    Les fenêtres SYGET sont embarquées en iframe avec une URL stable
    (`/syget-app/…?injs_user=…`) : sans directive explicite, un rechargement
    du hub peut réafficher le document mis en cache (heuristique) au lieu du
    rendu courant. `no-store` garantit un rendu frais à chaque navigation.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        if response.get("Content-Type", "").startswith("text/html"):
            response["Cache-Control"] = "no-store, max-age=0, must-revalidate"
            response["Pragma"] = "no-cache"
            response["Expires"] = "0"
        return response
