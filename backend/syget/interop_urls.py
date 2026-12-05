from django.urls import path

from syget.views import (
    InteropDepublierSeanceView,
    InteropEvenementAcquitterView,
    InteropEvenementsListView,
    InteropNotifierPointageView,
    InteropSeanceAttendusView,
    InteropSeanceDetailView,
    InteropSeancesListView,
)

urlpatterns = [
    path("seances/", InteropSeancesListView.as_view(), name="interop-seances-list"),
    path("seances/<uuid:seance_uuid>/", InteropSeanceDetailView.as_view(), name="interop-seance-detail"),
    path(
        "seances/<uuid:seance_uuid>/etudiants-attendus/",
        InteropSeanceAttendusView.as_view(),
        name="interop-seance-attendus",
    ),
    path(
        "seances/<uuid:seance_uuid>/notifier-pointage/",
        InteropNotifierPointageView.as_view(),
        name="interop-seance-notifier-pointage",
    ),
    path(
        "seances/<uuid:seance_uuid>/depublier/",
        InteropDepublierSeanceView.as_view(),
        name="interop-seance-depublier",
    ),
    path("evenements/", InteropEvenementsListView.as_view(), name="interop-evenements-list"),
    path(
        "evenements/<uuid:event_id>/acquitter/",
        InteropEvenementAcquitterView.as_view(),
        name="interop-evenement-acquitter",
    ),
]
