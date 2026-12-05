from django.contrib import admin

from syget.models import (
    ExternalEntityMapping,
    InstantaneAttendusSeance,
    SeancePublicationRegistry,
    SygetFormation,
    SygetGroupe,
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
