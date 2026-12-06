"""Commande : remplit le Paramétrage SYGET depuis le Tableau de bord Référentiels."""

import json

from django.core.management.base import BaseCommand

from syget.push_parametrage import SLUGS_LIES, pousser_parametrage_vers_syget


class Command(BaseCommand):
    help = (
        "Pousse les huit liaisons du Tableau de bord Référentiels INJS LMD vers le "
        "Paramétrage SYGET (idempotent, non destructif)."
    )

    def add_arguments(self, parser):
        parser.add_argument(
            "--slugs",
            nargs="*",
            default=None,
            help=f"Liaisons à pousser (défaut : toutes). Disponibles : {', '.join(SLUGS_LIES)}",
        )
        parser.add_argument("--utilisateur", default=None, help="Compte SSO INJS LMD transmis à SYGET.")

    def handle(self, *args, **options):
        resultat = pousser_parametrage_vers_syget(
            slugs=options.get("slugs"),
            utilisateur=options.get("utilisateur"),
        )
        self.stdout.write(json.dumps(resultat, ensure_ascii=False, indent=2))
        if not resultat.get("ok"):
            self.stderr.write(self.style.ERROR(resultat.get("detail", "Échec du remplissage.")))
            raise SystemExit(1)
        synthese = resultat.get("synthese") or {}
        self.stdout.write(
            self.style.SUCCESS(
                "Paramétrage SYGET rempli : "
                f"{synthese.get('sections_traitees', 0)} section(s), "
                f"{synthese.get('cree', 0)} valeur(s) créée(s), "
                f"{synthese.get('mis_a_jour', 0)} mise(s) à jour."
            )
        )
