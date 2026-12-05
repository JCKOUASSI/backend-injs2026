"""
Vues DRF SYGET + Interop intégrées dans INJS LMD (`backend/syget`).
"""

from __future__ import annotations

import datetime
import uuid
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from syget.models import (
    ExternalEntityMapping,
    SeancePublicationRegistry,
    SygetFormation,
    SygetGroupe,
    SygetModule,
    SygetSeance,
    SygetSpecialite,
    SygetTypeFormation,
    SyncOutboxEvent,
)
from syget.serializers import (
    ExternalEntityMappingSerializer,
    SygetFormationSerializer,
    SygetGroupeSerializer,
    SygetModuleSerializer,
    SygetSeanceSerializer,
    SygetSpecialiteSerializer,
    SygetTypeFormationSerializer,
    SyncOutboxEventSerializer,
)
from syget.planning_engine import (
    auditer_tous_les_conflits,
    generer_planning_groupe,
)
from syget.services import (
    SygetInteropError,
    construire_payload_seance,
    depublier_seance,
    notifier_pointage,
    publier_seance,
)
from syget.sync_referentiels import synchroniser_referentiels_injs_vers_syget


def _err(code: str, message: str, http_status: int) -> Response:
    return Response(
        {
            "code": code,
            "message": message,
            "details": {},
            "request_id": str(uuid.uuid4()),
            "fields": {},
        },
        status=http_status,
    )


class SygetSpecialiteViewSet(viewsets.ModelViewSet):
    queryset = SygetSpecialite.objects.all()
    serializer_class = SygetSpecialiteSerializer
    permission_classes = [IsAuthenticated]


class SygetTypeFormationViewSet(viewsets.ModelViewSet):
    queryset = SygetTypeFormation.objects.all()
    serializer_class = SygetTypeFormationSerializer
    permission_classes = [IsAuthenticated]


class SygetModuleViewSet(viewsets.ModelViewSet):
    queryset = SygetModule.objects.select_related("specialite").all()
    serializer_class = SygetModuleSerializer
    permission_classes = [IsAuthenticated]


class SygetFormationViewSet(viewsets.ModelViewSet):
    queryset = SygetFormation.objects.select_related("type_formation").all()
    serializer_class = SygetFormationSerializer
    permission_classes = [IsAuthenticated]

    @action(detail=True, methods=["get"], url_path="seances")
    def seances(self, request, pk=None):
        formation = self.get_object()
        qs = SygetSeance.objects.filter(groupe__formation=formation).select_related("groupe", "module")
        return Response(SygetSeanceSerializer(qs, many=True).data)


class SygetGroupeViewSet(viewsets.ModelViewSet):
    queryset = SygetGroupe.objects.select_related("formation").all()
    serializer_class = SygetGroupeSerializer
    permission_classes = [IsAuthenticated]

    @action(detail=True, methods=["post"], url_path="publier")
    def publier(self, request, pk=None):
        groupe = self.get_object()
        seances = list(SygetSeance.objects.filter(groupe=groupe).order_by("date", "heure_debut"))
        publiees = 0
        inchangees = 0
        verrouillees = 0
        uuids = []
        for s in seances:
            try:
                reg, changed = publier_seance(s)
                uuids.append(str(reg.seance_uuid))
                if changed:
                    publiees += 1
                else:
                    inchangees += 1
            except SygetInteropError:
                verrouillees += 1
        return Response(
            {
                "groupe_id": groupe.pk,
                "total_seances": len(seances),
                "publiees": publiees,
                "inchangees": inchangees,
                "verrouillees": verrouillees,
                "seances_uuids": uuids,
            }
        )

    @action(detail=True, methods=["post"], url_path="generer-planning")
    def generer_planning(self, request, pk=None):
        groupe = self.get_object()
        module_id = request.data.get("module")
        module = SygetModule.objects.filter(pk=module_id).first()
        if not module:
            return _err("VALIDATION_ERROR", "Module SYGET invalide.", 400)
        try:
            date_debut = datetime.date.fromisoformat(str(request.data.get("date_debut")))
            heure_debut = datetime.time.fromisoformat(str(request.data.get("heure_debut", "08:00")))
            heure_fin = datetime.time.fromisoformat(str(request.data.get("heure_fin", "10:00")))
            nb_seances = min(max(int(request.data.get("nb_seances", 5)), 1), 60)
        except (TypeError, ValueError):
            return _err("VALIDATION_ERROR", "Paramètres de date/horaire/nb_seances invalides.", 400)

        dry_run = bool(request.data.get("dry_run", False))
        result = generer_planning_groupe(
            groupe=groupe,
            module=module,
            date_debut=date_debut,
            nb_seances=nb_seances,
            heure_debut=heure_debut,
            heure_fin=heure_fin,
            site_nom=str(request.data.get("site_nom", "INJS Marcory")),
            batiment_nom=str(request.data.get("batiment_nom", "Bloc A")),
            salle_nom=str(request.data.get("salle_nom", "")),
            formateur_nom=str(request.data.get("formateur_nom", "")),
            formateur_prenom=str(request.data.get("formateur_prenom", "")),
            dry_run=dry_run,
        )
        return Response(result, status=status.HTTP_200_OK if dry_run else status.HTTP_201_CREATED)


class SygetSeanceViewSet(viewsets.ModelViewSet):
    queryset = SygetSeance.objects.select_related("groupe", "groupe__formation", "module").all()
    serializer_class = SygetSeanceSerializer
    permission_classes = [IsAuthenticated]

    @action(detail=False, methods=["get"], url_path="conflits")
    def conflits(self, request):
        items = auditer_tous_les_conflits()
        return Response({"count": len(items), "conflits": items})

    @action(detail=True, methods=["post"], url_path="publier")
    def publier(self, request, pk=None):
        seance = self.get_object()
        try:
            reg, changed = publier_seance(seance)
        except SygetInteropError as exc:
            return _err(exc.code, exc.message, exc.status)
        payload = construire_payload_seance(reg)
        payload["changed"] = changed
        return Response(payload, status=status.HTTP_201_CREATED if changed and reg.version == 1 else status.HTTP_200_OK)


class ExternalEntityMappingViewSet(viewsets.ModelViewSet):
    queryset = ExternalEntityMapping.objects.all()
    serializer_class = ExternalEntityMappingSerializer
    permission_classes = [IsAuthenticated]


class SygetSyncReferentielsView(APIView):
    """POST /api/syget/sync-referentiels/ — synchronise les référentiels INJS LMD vers SYGET."""

    permission_classes = [IsAuthenticated]

    def post(self, request):
        summary = synchroniser_referentiels_injs_vers_syget()
        return Response({"status": "ok", "sync": summary})


# ── Endpoints Interop canoniques (/api/interop/*) ─────────────────────────────


class InteropSeancesListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        qs = SeancePublicationRegistry.objects.select_related(
            "seance", "seance__groupe", "seance__groupe__formation", "seance__module"
        )
        if request.query_params.get("publiees_seulement", "true").lower() not in ("0", "false", "no"):
            qs = qs.exclude(statut=SeancePublicationRegistry.Statut.DEPUBLIEE)
        items = [construire_payload_seance(reg) for reg in qs[:500]]
        return Response({"count": len(items), "seances": items})


class InteropSeanceDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, seance_uuid):
        reg = SeancePublicationRegistry.objects.filter(seance_uuid=seance_uuid).first()
        if not reg:
            return _err("NOT_FOUND", "Séance introuvable.", 404)
        return Response(construire_payload_seance(reg))


class InteropSeanceAttendusView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, seance_uuid):
        reg = SeancePublicationRegistry.objects.filter(seance_uuid=seance_uuid).first()
        if not reg:
            return _err("NOT_FOUND", "Séance introuvable.", 404)
        inst = reg.instantanes_attendus.first()
        return Response(
            {
                "seance_uuid": str(reg.seance_uuid),
                "statut": reg.statut,
                "version": reg.version,
                "effectif": inst.effectif if inst else 0,
                "liste": inst.liste if inst else [],
                "base": inst.base if inst else "INJS_LMD",
                "frozen_at": inst.frozen_at.isoformat() if inst else None,
            }
        )


class InteropNotifierPointageView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, seance_uuid):
        reg = SeancePublicationRegistry.objects.filter(seance_uuid=seance_uuid).first()
        if not reg:
            return _err("NOT_FOUND", "Séance introuvable.", 404)
        etat = str(request.data.get("etat_pointage") or "")
        try:
            nb = int(request.data.get("nb_pointages", 0))
        except (TypeError, ValueError):
            return _err("VALIDATION_ERROR", "nb_pointages doit être un entier.", 400)
        try:
            res = notifier_pointage(reg, etat_pointage=etat, nb_pointages=nb)
        except SygetInteropError as exc:
            return _err(exc.code, exc.message, exc.status)
        return Response(res)


class InteropDepublierSeanceView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, seance_uuid):
        reg = SeancePublicationRegistry.objects.filter(seance_uuid=seance_uuid).first()
        if not reg:
            return _err("NOT_FOUND", "Séance introuvable.", 404)
        motif = str(request.data.get("motif", ""))
        try:
            reg = depublier_seance(reg, motif=motif)
        except SygetInteropError as exc:
            return _err(exc.code, exc.message, exc.status)
        return Response(construire_payload_seance(reg, event_type=SyncOutboxEvent.EventType.SEANCE_DEPUBLIEE))


class InteropEvenementsListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        qs = SyncOutboxEvent.objects.select_related("registre").order_by("created_at", "id")
        if request.query_params.get("non_consommes", "true").lower() not in ("0", "false", "no"):
            qs = qs.filter(consomme_par_pull=False)
        data = SyncOutboxEventSerializer(qs[:300], many=True).data
        return Response({"count": len(data), "evenements": data})


class InteropEvenementAcquitterView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, event_id):
        ev = SyncOutboxEvent.objects.filter(event_uuid=event_id).first()
        if not ev:
            return _err("NOT_FOUND", "Événement introuvable.", 404)
        if not ev.consomme_par_pull:
            ev.consomme_par_pull = True
            ev.save(update_fields=["consomme_par_pull"])
        return Response(
            {
                "event_uuid": str(ev.event_uuid),
                "consomme_par_pull": ev.consomme_par_pull,
                "statut_livraison": ev.statut_livraison,
            }
        )
