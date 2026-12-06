from django.urls import path
from rest_framework.routers import DefaultRouter

from syget.views import (
    ExternalEntityMappingViewSet,
    SygetParametrageSyncView,
    SygetFormationViewSet,
    SygetGroupeViewSet,
    SygetModuleViewSet,
    SygetSeanceViewSet,
    SygetSpecialiteViewSet,
    SygetSyncReferentielsView,
    SygetTypeFormationViewSet,
)

router = DefaultRouter()
router.register("specialites", SygetSpecialiteViewSet, basename="syget-specialite")
router.register("types-formation", SygetTypeFormationViewSet, basename="syget-type-formation")
router.register("modules", SygetModuleViewSet, basename="syget-module")
router.register("formations", SygetFormationViewSet, basename="syget-formation")
router.register("groupes", SygetGroupeViewSet, basename="syget-groupe")
router.register("seances", SygetSeanceViewSet, basename="syget-seance")
router.register("mappings", ExternalEntityMappingViewSet, basename="syget-mapping")

urlpatterns = [
    path("sync-referentiels/", SygetSyncReferentielsView.as_view(), name="syget-sync-referentiels"),
    path(
        "parametrage/sync/",
        SygetParametrageSyncView.as_view(),
        name="syget-parametrage-sync",
    ),
] + router.urls
