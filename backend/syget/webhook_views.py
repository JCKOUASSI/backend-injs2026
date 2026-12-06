"""Récepteur du webhook SYGET (epdtinjs) — sens retour push vers INJS LMD.

Contrat vérifié sur ``livrer_evenements_outbox_vers_presences_qr``
(``epdtinjs/apps/injs_lmd/services/sync_presences.py``) :

- ``POST`` avec corps JSON (sérialisation ``sort_keys=True`` côté SYGET) ;
- ``X-SYGET-Signature: sha256=<hmac_sha256(secret, corps)>`` ;
- ``X-SYGET-Event-Type: SEANCE_PUBLIEE|SEANCE_MODIFIEE|…`` ;
- ``X-Idempotency-Key: <clé unique de l'événement>`` ;
- aucune redirection suivie par l'émetteur : répondre 2xx pour acquitter.

Côté SYGET, ce webhook s'active avec ``PRESENCES_QR_WEBHOOK_URL`` (URL **HTTPS**
exigée par la validation epdtinjs) et ``PRESENCES_QR_WEBHOOK_SECRET``. En
développement local sans HTTPS, le canal pull
(``manage.py tirer_evenements_syget``) couvre le même besoin.

L'authentification est **uniquement** par signature : la vue n'exige pas de
session ni de JWT, mais refuse tout appel si le secret n'est pas configuré.
"""

from __future__ import annotations

import json
import logging
import os

from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from syget.inbound import SygetInboundError, ingester_evenement_syget, signature_valide
from syget.models import SygetInboundEvent

logger = logging.getLogger(__name__)

SECRET_ENV = "SYGET_WEBHOOK_SECRET"
ENTETE_SIGNATURE = "HTTP_X_SYGET_SIGNATURE"
ENTETE_TYPE = "HTTP_X_SYGET_EVENT_TYPE"
ENTETE_IDEMPOTENCE = "HTTP_X_IDEMPOTENCY_KEY"


def secret_webhook() -> str:
    """Secret partagé avec SYGET (vide = webhook désactivé)."""
    return os.environ.get(SECRET_ENV, "").strip()


@extend_schema(exclude=True)
class SygetWebhookView(APIView):
    """``POST /api/interop/webhook/syget/`` — réception signée des événements SYGET."""

    authentication_classes: list = []
    permission_classes = [AllowAny]

    def post(self, request):
        secret = secret_webhook()
        if not secret:
            return Response(
                {"detail": f"Webhook SYGET désactivé : {SECRET_ENV} n'est pas configuré."},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )

        corps = request.body or b""
        if not signature_valide(corps, request.META.get(ENTETE_SIGNATURE, ""), secret):
            logger.warning("Webhook SYGET : signature invalide depuis %s", request.META.get("REMOTE_ADDR"))
            return Response(
                {"detail": "Signature SYGET invalide."}, status=status.HTTP_403_FORBIDDEN
            )

        try:
            payload = json.loads(corps.decode("utf-8") or "{}")
        except (UnicodeDecodeError, ValueError):
            return Response(
                {"detail": "Corps JSON invalide."}, status=status.HTTP_400_BAD_REQUEST
            )
        if not isinstance(payload, dict):
            return Response(
                {"detail": "Corps JSON invalide : objet attendu."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        cle = (request.META.get(ENTETE_IDEMPOTENCE) or payload.get("idempotency_key") or "").strip()
        if not cle:
            return Response(
                {"detail": "Clé d'idempotence absente (X-Idempotency-Key)."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        type_evt = (request.META.get(ENTETE_TYPE) or payload.get("event_type") or "").strip()
        if not type_evt:
            return Response(
                {"detail": "Type d'événement absent (X-SYGET-Event-Type)."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            resultat = ingester_evenement_syget(
                event_type=type_evt,
                payload=payload,
                idempotency_key=cle,
                canal=SygetInboundEvent.Canal.PUSH,
                event_uuid=payload.get("event_uuid"),
            )
        except SygetInboundError as exc:
            return Response({"detail": exc.message, "code": exc.code}, status=exc.http_status)

        return Response(resultat, status=status.HTTP_200_OK)
