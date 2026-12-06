#!/usr/bin/env python
"""Étape A3 — vérification systématique du rendu fragment des routes métier SYGET.

Inventaire RÉEL extrait du résolveur d'URL epdtinjs (aucune route inventée,
aucune omise) :
  - périmètre vérifié : les routes métier rendues en GET (listes, détails,
    écrans contextuels, imports, exports, pages htmx, dashboards) ;
  - exclues et documentées : admin Django/Unfold (324 routes, traitement
    spécifique), login/logout (authentification unique INJS LMD), API JSON
    (consommées directement, pas de rendu fragment), routes d'écriture
    POST/PUT/DELETE (vérifiées par familles représentatives — rapports A1/A5).

Chaque route est :
  1. instanciée avec les PK de démonstration réels (base epdtinjs) ;
  2. demandée en mode fragment au proxy INJS LMD (X-INJS-LMD-FRAGMENT: 1) ;
  3. validée : HTTP 200, aucun <html>/<head>/<body>, conteneur
     .syget-fragment présent, contenu non vide, librairies vendor retirées,
     aucune trace de nav bar SYGET hors CSS.

Usage :
    cd epdtinjs && DJANGO_USE_SQLITE=1 .venv/bin/python \
        ../scripts/verifier_fragments_syget_a3.py [--base-url http://127.0.0.1:3000]
Rapport : docs/rapport-a3-routes-integrees.md (réécrit à chaque exécution).
"""
from __future__ import annotations

import argparse
import os
import re
import sys
import urllib.error
import urllib.request
from collections import OrderedDict

import django

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "epdtinjs"))
django.setup()

from django.urls import URLPattern, URLResolver, get_resolver  # noqa: E402

PREFIXE = "/syget-app"
UTILISATEUR = "admin"

# ── PK de démonstration (base réelle, seed_demo_syget) ─────────────────────


def _pk(modele, defaut=None):
    try:
        obj = modele.objects.order_by("pk").first()
        return obj.pk if obj else defaut
    except Exception:
        return defaut


def construire_pk() -> dict:
    from apps.auditeurs.models import Auditeur
    from apps.formations.models import Formation
    from apps.groupes.models import Groupe
    from apps.parametrage.models import Batiment, Grade, JourFerie, Salle, Site, Vague
    from apps.referentiels.models import Module, TypeFormation
    from apps.seances.models import Seance
    from apps.simulation.models import ScenarioSimulation

    pk = {
        "formation": _pk(Formation, 1),
        "groupe": _pk(Groupe, 1),
        "auditeur": _pk(Auditeur, 1),
        "seance": _pk(Seance, 1),
        "site": _pk(Site, 1),
        "batiment": _pk(Batiment, 1),
        "salle": _pk(Salle, 1),
        "jour_ferie": _pk(JourFerie),
        "type_formation": _pk(TypeFormation, 1),
        "grade": _pk(Grade, 1),
        "vague": _pk(Vague, 1),
        "module": _pk(Module, 1),
        "scenario": _pk(ScenarioSimulation, 1),
    }
    return pk


# Contexte de résolution du paramètre générique <pk> selon le préfixe de route.
PK_PAR_PREFIXE = [
    ("formations/formateurs/", "formateur"),
    ("formations/", "formation"),
    ("auditeurs/", "auditeur"),
    ("groupes/", "groupe"),
    ("seances/", "seance"),
    ("parametrage/types/", "type_formation"),
    ("parametrage/grades/", "grade"),
    ("parametrage/vagues/", "vague"),
    ("parametrage/sites/", "site"),
    ("parametrage/batiments/", "batiment"),
    ("parametrage/salles/", "salle"),
    ("parametrage/jours-feries/", "jour_ferie"),
    ("parametrage/modules/", "module"),
    ("referentiels/modules/", "module"),
    ("referentiels/types/", "type_formation"),
    ("simulation/scenarios/", "scenario"),
]


def instancier(chemin: str, pk: dict):
    """Remplace les convertisseurs d'URL par des PK réels ; None si impossible."""

    def valeur(nom: str, chemin_partiel: str):
        if nom in ("pk", "id"):
            for prefixe, cle in PK_PAR_PREFIXE:
                if chemin_partiel.startswith(prefixe) or f"/{prefixe}" in f"/{chemin_partiel}":
                    return pk.get(cle)
            return pk.get("formation")
        for cle in pk:
            if nom == cle or nom == f"{cle}_pk" or nom == f"{cle}_id" or nom.startswith(cle):
                return pk.get(cle)
        return None

    def sub(m):
        conv, nom = m.group(1), m.group(2)
        v = valeur(nom, chemin)
        if v is None:
            return None
        if conv in ("int", "pk", "id"):
            return str(v)
        return str(v)  # slug/str/uuid : démo = valeur simple

    morceaux = []
    for part in chemin.split("/"):
        m = re.fullmatch(r"<(?:(\w+):)?(\w+)>", part)
        if m:
            r = sub(m)
            if r is None:
                return None
            morceaux.append(r)
        else:
            morceaux.append(part)
    return "/".join(morceaux)


# ── Inventaire réel ────────────────────────────────────────────────────────


def inventaire():
    """Parcourt le résolveur epdtinjs : (chemin, famille, methode_principale)."""
    routes = []

    def famille(chemin: str) -> str:
        if chemin.startswith("admin/"):
            return "admin-unfold"
        if chemin.startswith("api/") or "/api/" in chemin:
            return "api-json"
        if chemin.startswith(("login", "logout")):
            return "authentification"
        for debut, nom in [
            ("formations/", "formations"), ("auditeurs/", "auditeurs"),
            ("groupes/", "groupes"), ("seances/", "seances"),
            ("parametrage/", "parametrage"), ("referentiels/", "referentiels"),
            ("simulation/", "simulation"), ("injs-lmd/", "interop-injs-lmd"),
            ("livrables", "livrables"), ("accueil", "accueil"),
        ]:
            if chemin.startswith(debut):
                return nom
        return "racine"

    def walk(resolver, prefixe=""):
        for entree in resolver.url_patterns:
            if isinstance(entree, URLResolver):
                walk(entree, prefixe + str(entree.pattern))
            elif isinstance(entree, URLPattern):
                chemin = (prefixe + str(entree.pattern)).rstrip("$^")
                routes.append((chemin, famille(chemin), entree))

    walk(get_resolver())
    return routes


def est_get_lisible(callback) -> bool:
    """Route rendue en GET (page/écran) vs écriture seule (POST/DELETE…)."""
    vue = getattr(callback, "view_class", None)
    if vue is not None:
        noms = getattr(vue, "http_method_names", ["get", "post"])
        if "get" not in noms:
            return False
        # Vues d'action ponctuelle (toggle, delete, auto-generate, import
        # POST) : GET non significatif — familles « écriture ».
        nom_classe = vue.__name__
        if re.search(r"(Delete|Toggle|AutoGenerate|Copier|Relancer|Notifier|Acquitter|Depublier|Publier|Livrer)", nom_classe):
            return False
        return True
    # Vues fonction : GET par défaut sauf nommage d'écriture.
    nom = getattr(callback, "__name__", "")
    return not re.search(r"(delete|toggle|auto_generate|relancer|notifier|acquitter|depublier)", nom)


# ── Vérification fragment ─────────────────────────────────────────────────


def verifier_fragment(url: str):
    """Renvoie (statut, categorie, problemes) — categorie parmi :
    fragment | fichier | htmx | ecriture-405 | erreur."""
    req = urllib.request.Request(url, headers={
        "X-INJS-LMD-FRAGMENT": "1",
        "Accept": "text/html",
    })
    try:
        with urllib.request.urlopen(req, timeout=120) as resp:
            statut = resp.status
            type_contenu = resp.headers.get("Content-Type", "")
            brut = resp.read()
    except urllib.error.HTTPError as err:
        statut = err.code
        type_contenu = err.headers.get("Content-Type", "") if err.headers else ""
        brut = err.read()
    except Exception as exc:  # noqa: BLE001
        return 0, "erreur", [f"erreur réseau : {exc}"]

    if statut == 405:
        # Route d'écriture (POST/DELETE…) : le GET la refuse — comportement
        # attendu, reclassée « écriture » dans le rapport.
        return statut, "ecriture-405", []
    if statut != 200:
        return statut, "erreur", [f"HTTP {statut}"]

    if "text/html" not in type_contenu:
        # Téléchargement de fichier (export Excel, PDF, DOCX, ZIP…) : flux
        # binaire servi tel quel par le proxy — pas un fragment.
        if not brut:
            return statut, "fichier", ["corps vide"]
        return statut, "fichier", []

    corps = brut.decode("utf-8", errors="replace")
    if 'class="syget-fragment"' not in corps and "<html" not in corps:
        # Partiel htmx (ex. preview-htmx) : fragment de tableau destiné à un
        # swap htmx, sans conteneur ni page — valide en soi.
        if re.search(r"<(tr|td|th|tbody|div)\b", corps):
            return statut, "htmx", []
        return statut, "erreur", ["conteneur .syget-fragment absent"]

    problemes = []
    if "<html" in corps or "<head>" in corps or "<body" in corps:
        problemes.append("structure <html> résiduelle")
    if 'class="syget-fragment"' not in corps:
        problemes.append("conteneur .syget-fragment absent")
    if "bootstrap.bundle.min.js" in corps or "jquery-3.6.0" in corps:
        problemes.append("librairie vendor non retirée")
    hors_css = re.sub(r"<style.*?</style>", "", corps, flags=re.S)
    if 'class="app-sidebar"' in hors_css or 'class="main-topbar"' in hors_css:
        problemes.append("nav bar SYGET résiduelle dans le DOM")
    m = re.search(r'<div class="syget-fragment">(.*)', corps, re.S)
    contenu = (m.group(1) if m else hors_css).strip()
    if len(contenu) < 40:
        problemes.append("contenu vide ou trop court")
    return statut, ("fragment" if not problemes else "erreur"), problemes


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--base-url", default="http://127.0.0.1:3000")
    ap.add_argument("--rapport", default=os.path.join(os.path.dirname(__file__), "..", "docs", "rapport-a3-routes-integrees.md"))
    args = ap.parse_args()

    pk = construire_pk()
    routes = inventaire()

    integrees, exclues_admin, exclues_auth, exclues_api, exclues_ecriture, non_instanciables = [], [], [], [], [], []
    par_famille = OrderedDict()

    for chemin, famille, entree in routes:
        if famille == "admin-unfold":
            exclues_admin.append(chemin)
            continue
        if famille == "authentification":
            exclues_auth.append(chemin)
            continue
        if famille == "api-json":
            exclues_api.append(chemin)
            continue
        if not est_get_lisible(entree.callback):
            exclues_ecriture.append(chemin)
            continue
        concret = instancier(chemin, pk)
        if concret is None:
            non_instanciables.append(chemin)
            continue
        url = f"{args.base_url}{PREFIXE}/{concret}?injs_user={UTILISATEUR}"
        statut, categorie, problemes = verifier_fragment(url)
        if categorie == "ecriture-405":
            exclues_ecriture.append(chemin + "  (405 en GET)")
            continue
        resultat = {
            "chemin": chemin,
            "url": concret,
            "famille": famille,
            "statut": statut,
            "categorie": categorie,
            "ok": categorie in ("fragment", "fichier", "htmx"),
            "problemes": problemes,
        }
        integrees.append(resultat)
        par_famille.setdefault(famille, []).append(resultat)

    ok = sum(1 for r in integrees if r["ok"])
    ko = [r for r in integrees if not r["ok"]]

    lignes = [
        "# Rapport A3 — routes métier SYGET intégrées en rendu fragment",
        "",
        f"> Généré par `scripts/verifier_fragments_syget_a3.py` (base-url {args.base_url},",
        f"> profil `{UTILISATEUR}`). Inventaire réel du résolveur epdtinjs : aucune route",
        "> inventée, aucune omise (les exclues sont listées ci-dessous).",
        "",
        "## Synthèse",
        "",
        f"- Routes métier **vérifiées** : **{len(integrees)}** — {ok} conformes "
        f"(fragments {sum(1 for r in integrees if r['categorie'] == 'fragment')}, "
        f"fichiers {sum(1 for r in integrees if r['categorie'] == 'fichier')}, "
        f"htmx {sum(1 for r in integrees if r['categorie'] == 'htmx')}), {len(ko)} en anomalie.",
        f"- Exclues (documentées) : admin Django/Unfold **{len(exclues_admin)}**, authentification **{len(exclues_auth)}**,",
        f"  API JSON **{len(exclues_api)}**, écriture seule (POST/DELETE, vérifiées par familles représentatives A1/A5) **{len(exclues_ecriture)}**.",
        f"- Non instanciables avec les PK de démo (paramètre sans donnée) : {len(non_instanciables)}.",
        "",
        "## Résultats par famille",
        "",
        "| Famille | Routes | Conformes | Anomalies |",
        "|---|---|---|---|",
    ]
    for famille, resultats in par_famille.items():
        bons = sum(1 for r in resultats if r["ok"])
        lignes.append(f"| {famille} | {len(resultats)} | {bons} | {len(resultats) - bons} |")
    lignes += ["", "## Détail des routes vérifiées", "",
               "Catégories : `fragment` = page injectable conforme ; `fichier` = téléchargement",
               "(export Excel/PDF/DOCX/ZIP, flux binaire servi tel quel) ; `htmx` = partiel de swap.",
               "", "| Route | URL de démo | Famille | HTTP | Catégorie | Verdict |", "|---|---|---|---|---|---|"]
    for r in integrees:
        verdict = "✅ conforme" if r["ok"] else "❌ " + "; ".join(r["problemes"])
        lignes.append(f"| `{r['chemin']}` | `{r['url']}` | {r['famille']} | {r['statut']} | {r['categorie']} | {verdict} |")
    if ko:
        lignes += ["", "## Anomalies à traiter", ""]
        for r in ko:
            lignes.append(f"- `{r['chemin']}` ({r['url']}) : " + "; ".join(r["problemes"]))
    lignes += [
        "",
        "## Routes exclues (périmètre documenté)",
        "",
        f"- **Admin Django/Unfold ({len(exclues_admin)})** : traitement spécifique — tableau de bord",
        "  Administration injecté en fragment, écrans Unfold ouverts en onglet dédié (réserve A1 §3.3).",
        f"- **Authentification ({len(exclues_auth)})** : `login/`, `logout/` — jamais affichés : SSO",
        "  INJS LMD (authentification unique, en-tête X-INJS-LMD-USER du proxy).",
        f"- **API JSON ({len(exclues_api)})** : consommées directement (registre Interop, outbox,",
        "  formations/groupes pour les sélecteurs) — pas de rendu HTML fragment.",
        f"- **Écriture seule ({len(exclues_ecriture)})** : POST/PUT/DELETE (suppressions, toggles,",
        "  auto-génération, imports POST, relance outbox…) — non testées en GET pour ne pas",
        "  altérer les données de démo ; le cycle écriture complet (POST → 302 → fragment) est",
        "  validé par familles représentatives (rapport A1 §2 : jours fériés, formulaires de",
        "  formation) et par les suites automatisées.",
        "",
        "### Liste des routes d'écriture (non GET)",
        "",
    ]
    lignes += [f"- `{c}`" for c in sorted(exclues_ecriture)]
    if non_instanciables:
        lignes += ["", "### Routes non instanciables avec les PK de démo", ""]
        lignes += [f"- `{c}`" for c in sorted(non_instanciables)]
    lignes.append("")

    rapport = os.path.abspath(args.rapport)
    os.makedirs(os.path.dirname(rapport), exist_ok=True)
    with open(rapport, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lignes))

    print(f"vérifiées : {len(integrees)} | conformes : {ok} | anomalies : {len(ko)}")
    for r in ko:
        print("  ANOMALIE", r["chemin"], "->", "; ".join(r["problemes"]))
    print("rapport :", rapport)
    return 1 if ko else 0


if __name__ == "__main__":
    raise SystemExit(main())
