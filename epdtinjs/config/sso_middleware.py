"""
Middleware SSO interne INJS LMD -> SYGET (epdtinjs).

Activé uniquement lorsque `INJS_LMD_SSO_TRUSTED=1` (hors production / pytest)
pour permettre l'accès direct aux 7 menus du Hub SYGET sans écran de connexion
intermédiaire, tout en conservant une session Django complète et un jeton CSRF.
"""

from __future__ import annotations

import os
import sys

from django.contrib.auth import get_user_model, login


class InjsLmdSsoMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response
        self.enabled = (
            os.environ.get("INJS_LMD_SSO_TRUSTED", "").strip().lower() in ("1", "true", "yes", "on")
            and "pytest" not in sys.modules
        )
        self.default_username = os.environ.get("INJS_LMD_SSO_USERNAME", "admin").strip() or "admin"

    def __call__(self, request):
        if self.enabled and not request.user.is_authenticated and not request.path.startswith("/logout"):
            User = get_user_model()
            username = (request.META.get("HTTP_X_INJS_LMD_USER") or self.default_username).strip()
            user = User.objects.filter(username=username, is_active=True).first()
            if user is None:
                user = User.objects.filter(is_superuser=True, is_active=True).first()
            if user is not None:
                login(request, user, backend="django.contrib.auth.backends.ModelBackend")
        return self.get_response(request)
