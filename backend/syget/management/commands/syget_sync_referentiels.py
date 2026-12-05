import json
from django.core.management.base import BaseCommand

from syget.sync_referentiels import synchroniser_referentiels_injs_vers_syget


class Command(BaseCommand):
    help = "Synchronise de manière idempotente les référentiels INJS LMD vers SYGET."

    def handle(self, *args, **options):
        summary = synchroniser_referentiels_injs_vers_syget()
        self.stdout.write(self.style.SUCCESS(json.dumps(summary, ensure_ascii=False)))
