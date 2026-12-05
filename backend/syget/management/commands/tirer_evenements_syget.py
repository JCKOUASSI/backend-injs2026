"""Commande ``tirer_evenements_syget`` : sens retour SYGET → INJS LMD (pull).

Consomme le flux incrémental d'événements de SYGET (epdtinjs) puis acquitte
chaque événement intégré. Utile en développement/sandbox où le webhook push
exige une URL HTTPS joignable ; en production, les deux canaux peuvent coexister
(la clé d'idempotence empêche toute double intégration).

Usage :
    python manage.py tirer_evenements_syget
    python manage.py tirer_evenements_syget --base-url http://127.0.0.1:8001 --limite 50
"""

from __future__ import annotations

import json

from django.core.management.base import BaseCommand

from syget.inbound import SygetInboundError, tirer_evenements_syget


class Command(BaseCommand):
    help = "Consomme les événements SYGET (epdtinjs) et les intègre dans INJS LMD (pull)."

    def add_arguments(self, parser):
        parser.add_argument(
            "--base-url",
            default="",
            help="Base SYGET (défaut : SYGET_UPSTREAM_URL ou http://127.0.0.1:8001).",
        )
        parser.add_argument(
            "--utilisateur",
            default="",
            help="Utilisateur SSO transmis à SYGET (défaut : INJS_LMD_SSO_USERNAME ou admin).",
        )
        parser.add_argument("--limite", type=int, default=200, help="Nombre maximal d'événements lus.")
        parser.add_argument(
            "--sans-acquittement",
            action="store_true",
            help="Lit et intègre sans acquitter côté SYGET (rejeu possible).",
        )

    def handle(self, *args, **options):
        try:
            bilan = tirer_evenements_syget(
                base_url=options["base_url"] or None,
                utilisateur=options["utilisateur"] or None,
                limite=max(1, int(options["limite"])),
                acquitter=not options["sans_acquittement"],
            )
        except SygetInboundError as exc:
            self.stderr.write(self.style.ERROR(f"{exc.code} : {exc.message}"))
            return
        except Exception as exc:  # noqa: BLE001 — commande de synchronisation, jamais bloquante
            self.stderr.write(self.style.ERROR(f"SYGET injoignable ou en erreur : {type(exc).__name__}"))
            return

        self.stdout.write(json.dumps(bilan, ensure_ascii=False, indent=2))
        if bilan.get("erreur"):
            self.stdout.write(self.style.WARNING(bilan["erreur"]))
        else:
            self.stdout.write(
                self.style.SUCCESS(
                    f"SYGET → INJS LMD : {bilan['lus']} lu(s), {bilan['integres']} intégré(s), "
                    f"{bilan['doublons']} doublon(s), {bilan['acquittes']} acquitté(s)."
                )
            )
