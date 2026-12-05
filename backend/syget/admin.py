from django.contrib import admin

from syget.models import (
    ExternalEntityMapping,
    InstantaneAttendusSeance,
    SeancePublicationRegistry,
    SygetFormation,
    SygetGroupe,
    SygetInboundEvent,
    SygetModule,
    SygetSeance,
    SygetSpecialite,
    SygetTypeFormation,
    SyncOutboxEvent,
)

admin.site.register(SygetSpecialite)
admin.site.register(SygetTypeFormation)
admin.site.register(SygetModule)
admin.site.register(SygetFormation)
admin.site.register(SygetGroupe)
admin.site.register(SygetSeance)
admin.site.register(ExternalEntityMapping)
admin.site.register(SeancePublicationRegistry)
admin.site.register(InstantaneAttendusSeance)
admin.site.register(SyncOutboxEvent)


@admin.register(SygetInboundEvent)
class SygetInboundEventAdmin(admin.ModelAdmin):
    """Événements reçus de SYGET (epdtinjs) — sens retour push/pull.

    Lecture seule : la trace d'intégration ne se corrige pas à la main, elle se
    rejoue depuis SYGET (la clé d'idempotence empêche les doublons).
    """

    list_display = (
        "created_at",
        "event_type",
        "seance_uuid",
        "canal",
        "statut",
        "version",
        "source_event_id",
    )
    list_filter = ("canal", "statut", "event_type")
    search_fields = ("idempotency_key", "event_type", "seance_uuid", "message")
    date_hierarchy = "created_at"
    ordering = ("-created_at",)
    readonly_fields = tuple(
        f.name for f in SygetInboundEvent._meta.fields
    )

    def has_add_permission(self, request):
        return False
