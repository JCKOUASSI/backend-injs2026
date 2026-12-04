# AUDIT COMPLET SYGET (SYGET-INJS)

**Mission :** Audit, architecture et préparation du remplacement de GET INJS APP par SYGET — **Mission 1, Livrable 1**.
**Application auditée :** SYGET (noms rencontrés : `SYGET`, `SYGET-INJS`, `epdtinjs-abj`, `epdtcpfae`, « Système de Gestion des Emplois du Temps - INJS Abidjan »).
**Rôle couvert :** architecte Django/Python, systèmes distribués, LMD, intégration API, SSO, PostgreSQL, React, DevOps, QA/E2E.
**Date de l'audit :** 2026-12-03 (lecture seule).
**Périmètre :** code, modèles, migrations, vues, URLs, templates, menus, workflows, API, sécurité, performance, tests, déploiement, interopérabilité.

---

## 0. Cadre méthodologique et honnêteté

### 0.1 Règles respectées

- **Aucune modification** du code applicatif, d'aucune migration Django, d'aucune base de données, d'aucune configuration de production. **Aucun déploiement. Aucune suppression. Aucun historique Git modifié. Aucun commit poussé.**
- Vérifications **lecture seule** effectuées réellement : `git rev-parse`, `git branch`, `git remote -v`, `git status`, `git diff`, `ls`, `grep`, `find`, `wc`, `curl` (vérification HTTP distante), exécution de **`python manage.py check`** (aucune écriture base ; résultat : `System check identified no issues (0 silenced).`) et introspection Django **`apps.get_models()`** via `manage.py shell` (aucune écriture ; résultat : **66 objets dont 60 modèles applicatifs**).
- **Audits antérieurs examinés avant tout** (exigence « ne pas recommencer sans examiner ») : voir §3. Cet audit **ne recommence pas** l'audit déjà réalisé dans `SYGET-INJS/AUDIT-SYGET/` ; il le reprend, le recoupe avec les sources réelles et **marque ses contradictions**.

### 0.2 Niveaux de preuve

Chaque affirmation technique importante est adossée à une **preuve** : `chemin:ligne`, classe, fonction, modèle, route, contrainte, commande ou test. Quatre statuts sont utilisés partout :

| Statut | Signification |
|---|---|
| **CONFORME** | Fait vérifié dans les sources ; fonctionne comme décrit. |
| **CONFORME AVEC RÉSERVES** | Fait vérifié, mais avec limites, lacunes ou conditions documentées. |
| **NON CONFORME** | Fait vérifié qui viole l'exigence ou le bon fonctionnement attendu. |
| **NON VÉRIFIABLE** | Non contrôlable en lecture seule ici (runtime, production, dépendance externe, donnée absente). |

**Distinction systématique :** *fait vérifié* (lu dans le code / produit par une commande lecture seule) ≠ *hypothèse* (à valider) ≠ *recommandation* (proposition, non appliquée). Les points non vérifiables sont listés en §19. Les décisions institutionnelles manquantes sont listées en §20.

---

## 1. Chemins réels des projets (1re exigence)

### 1.1 Chemins réels

| Élément | Chemin réel vérifié | Nature |
|---|---|---|
| **SYGET (app auditée)** | `/Users/jckouassi/injslmd-112026/SYGET-INJS` | Dépôt Git autonome + application Django `epdtinjs-abj` |
| Projet Django | `/Users/jckouassi/injslmd-112026/SYGET-INJS/config` (`config.settings`, `config.urls`, `config.wsgi`, `config.asgi`) | App projet `config` |
| Apps Django | `/Users/jckouassi/injslmd-112026/SYGET-INJS/apps/*` | 8 apps `apps.*` |
| Helpers partagés | `/Users/jckouassi/injslmd-112026/SYGET-INJS/shared` | **Pas** une app Django installée |
| `manage.py` | `/Users/jckouassi/injslmd-112026/SYGET-INJS/manage.py` | charge `.env` via `config.bootstrap_env.load_env`, `DJANGO_SETTINGS_MODULE=config.settings` |
| Templates globaux | `/Users/jckouassi/injslmd-112026/SYGET-INJS/templates` (`base.html`, `registration/login.html`, `home/`, `livrables/`, `404.html`) | `TEMPLATES[0].DIRS`, `APP_DIRS=True` |
| Templates par app | `/Users/jckouassi/injslmd-112026/SYGET-INJS/apps/<app>/templates/<app>/...` | 30 templates apps + 5 globaux |
| Statique | `/Users/jckouassi/injslmd-112026/SYGET-INJS/static`, `STATIC_ROOT=.../staticfiles`, `STATIC_URL=/static/` | Bootstrap/HTMX/flatpickr chargés par **CDN** dans `base.html` |
| Docs SYGET | `/Users/jckouassi/injslmd-112026/SYGET-INJS/docs` (`openapi.yaml`, `syget_injs_lmd/`, `specification_metier.md`, `generation_groupes_seances.md`, `reglage_scoring_salles.md`, `modeles`, `presences`, `audit*`) | références internes, **non revérifiées une à une** |
| **Audit antérieur SYGET** | `/Users/jckouassi/injslmd-112026/SYGET-INJS/AUDIT-SYGET` (`00_SYNTHESE_EXECUTIVE.md` … `14_CORRECTIONS_APPLIQUEES_LOT1.md`) | examiné (§3) |
| **Copie documentaire** | `/Users/jckouassi/injslmd-112026/Audit-SYGET` (`SYGET-INJS-copie`, `SYGET-INJS-source`, `captures_modules_syget`, `documents_fonctionnement_syget`, `exemples_seances_exportees`, `export_menus_syget`) | captures + copies ; **pas la source opérationnelle** |
| **Duplicata interne** | `/Users/jckouassi/injslmd-112026/SYGET-INJS/dossier_trvx`, `SYGET-INJS/.tmp`, `SYGET-INJS/artifacts`, `SYGET-INJS/logs`, `SYGET-INJS/livrables_syget`, `SYGET-INJS/test.sqlite3` | artefacts, **non exécutés comme code** |
| **Venv Python** | `/Users/jckouassi/injslmd-112026/SYGET-INJS/.venv` (Python 3.15.2, Django 5.2.20, django-unfold 0.111.0) | **suivi dans Git** (anomalie, voir §17) ; non utilisé pour modifier |
| **Dépôt principal (contexte mission)** | `/Users/jckouassi/injslmd-112026` (nom d'origine `backend-injs2026`) | **non Git** à la racine ; contient SYGET-INJS/, `backend` (INJS LMD), `frontend`, `get-injs-app`, `qr_badge_mobile`, etc. |

### 1.2 Accessibilité réelle des sources

- **Sources locales :** **accessibles** (lecture). Tous les fichiers listés ci-dessus existent et ont été lus.
- **Remote GitHub SYGET :** `origin = https://github.com/JCKOUASSI/epdtinjs-abj.git`. `git remote -v` vérifié.
- **Remote GitHub dépôt principal :** `https://github.com/JCKOUASSI/backend-injs2026`. **Vérification HTTP effectuée : `curl` renvoie `200`** pour `https://github.com/JCKOUASSI/backend-injs2026` et `https://api.github.com/repos/JCKOUASSI/backend-injs2026`. **Pas de 403 observé.** L'API `contents` renvoie les éléments racine. **Aucune affirmation sur le contenu distant au-delà de cette vérification** : l'analyse de faits s'appuie sur la **copie locale effectivement présente** (la source opérationnelle ici), pas sur une revue exhaustive du dépôt distant.
- **INJS LMD app voisine** (contexte, non objet de ce document) : `/Users/jckouassi/injslmd-112026/backend` (Django 5.1.4 + DRF 3.15.2, app `edts` = GET INJS ; app `presences` = Présences QR) + `/frontend` (React). Voir `AUDIT_GET_INJS_APP.md`.

---

## 2. Branches et commits (2e exigence)

**SYGET-INJS est un dépôt Git ; la racine `/Users/jckouassi/injslmd-112026` ne l'est pas.**

| Élément | Valeur vérifiée |
|---|---|
| **HEAD (commit)** | `6e6508761c572bf0b8f9a7ec64de496467becf88` |
| **HEAD résumé** | `6e650876 Comptes de démonstration : rendre les piles de recette utilisables` |
| **Branche courante** | `arena/e42869d7-epdtinjs-abj` |
| **Branches locales** | `arena/e42869d7-epdtinjs-abj` (courante), `main` |
| **Branches distantes** | `origin/HEAD -> origin/main`, `origin/main`, `origin/arena/c6800ddc-epdtinjs-abj`, `origin/arena/e42869d7-epdtinjs-abj` |
| **Remote** | `origin = https://github.com/JCKOUASSI/epdtinjs-abj.git` |
| **Diff `main...HEAD`** | `435 files changed, 71293 insertions(+), 911 deletions(-)` (vérifié `git diff --stat main...HEAD`) — la branche `arena/*` contient un lot de travail **non fusionné** dans `main` |
| **`git status --short`** | arbre **non propre** : modifications déjà présentes (`.coverage`, fichiers `.venv/bin/*`, `.venv` suivi, `.ruff_cache`, etc.). **Rien n'a été ajouté/modifié par cet audit.** Des modifications applicatives pré-existantes (ex. `apps/injs_lmd/models.py`, `apps/auditeurs/forms.py`, `apps/formations/*`, `apps/injs_lmd/migrations/*`, `apps/parametrage/migrations/*`, `apps/injs_lmd/management/commands/*`) étaient déjà présentes dans l'arbre de travail **avant** l'audit (mtime antérieur à la session) ; elles ne proviennent pas de ce contrôle et n'ont pas été touchées. |
| **CI branches** | `CI.yml` sur `main` + `channel1` ; workflows Docker `docker-main.yml` (`main`) + `docker-channel1.yml` (`channel1`) |

**Contradiction signalée :** l'audit antérieur `AUDIT-SYGET/00_SYNTHESE_EXECUTIVE.md` indique « Django 5.2.20 / Python 3.12 », `django-unfold`, `name epdtcpfae`, **122 migrations**, **Python 3.12** ; **mes vérifications sur ce checkout** montrent **Django 5.2.20, Python 3.15.2 (venv), cible déclarée Python 3.12, Unfold 0.111.0, `name epdtcpfae`, 104 fichiers de migration**. Détail en §3 et §16. L'audit antérieur a manifestement tourné sur une autre révision / un autre venv. La **branche courante** n'est pas `main` ni `channel1`. Voir §20 (décisions).

---

## 3. Audits antérieurs examinés (4e exigence)

### 3.1 Audit SYGET interne déjà réalisé — `SYGET-INJS/AUDIT-SYGET/`

Pack de 15 documents **examiné** : `00_SYNTHESE_EXECUTIVE.md`, `01_CARTOGRAPHIE_ARCHITECTURE.md`, `02_AUDIT_FONCTIONNEL.md`, `03_AUDIT_ALGORITHME_GENERATION.md`, `04_AUDIT_BASE_DONNEES.md`, `05_AUDIT_BACKEND_API.md`, `06_AUDIT_FRONTEND_UX_UI.md`, `07_AUDIT_SECURITE.md`, `08_AUDIT_PERFORMANCES.md`, `09_AUDIT_TESTS_QA.md`, `10_AUDIT_DEVOPS.md`, `11_REGISTRE_ANOMALIES.md`, `12_PLAN_CORRECTIONS.md`, `13_ARCHITECTURE_CIBLE.md`, `14_CORRECTIONS_APPLIQUEES_LOT1.md`. **Cet audit ne les recommence pas** ; il les recoupe et **cite leurs conclusions** comme « audit antérieur interne », en signalant divergences avec les sources réelles.

Verdict antérieur (00) : *« SYGET-INJS est un prototype très abouti / application pré-production, pas prêt pour la production réelle tel quel »*, CMMI ~2, secrets commités, `auth_db admin/admin`, `/livrables/` publics, `.env.production` tracké, `.venv` tracké, pas de backup, pas de `/health`, moteur non garanti, conflits non bloquants, **2 IDOR**, **2 échecs env `/tmp→/private/tmp`**, **2313 passed / 2 failed / 301 skipped / ~89,16 % coverage**, 124 fichiers ~1436-1437 tests, `ruff`/`black` propres. Lot 1 déjà appliqué selon `14_CORRECTIONS_APPLIQUEES_LOT1.md`. **Cet audit ne peut pas confirmer que toutes ces corrections sont effectives sans rejouer la suite** ; les correctifs visibles dans les sources sont cités.

### 3.2 Autre matériel documentaire SYGET examiné

- `/SYGET-INJS/livrables_syget/` : pack 7 livrables, `04_export_menus_SYGET_INJS.xlsx`, `05_export_seances_SYGET_INJS.xlsx`, `06_exemples_seances_exportees`, `07_documents_fonctionnement`, manuel `07b/07c`.
- `/Audit-SYGET/` (racine mission) : `SYGET-INJS-copie`, `SYGET-INJS-source`, `captures_modules_syget`, `documents_fonctionnement_syget`, `exemples_seances_exportees`, `export_menus_syget`. **Copies/captures, pas la source live.**
- `SYGET-INJS/dossier_trvx/`, `SYGET-INJS/.tmp`, `SYGET-INJS/artifacts`, `SYGET-INJS/logs`.
- `SYGET-INJS/docs/` interne **non revérifié ligne à ligne** (signalé `NON VÉRIFIABLE` partiel).

### 3.3 Contrôles lecture seule exécutés dans CE checkout

- `python manage.py check` → **`System check identified no issues (0 silenced).`** (CONFORME).
- `apps.get_models()` → **66 objets** : 60 applicatifs + `admin.LogEntry`, `auth.{User,Group,Permission}`, `contenttypes.ContentType`, `sessions.Session`.
- Comptages réels : **8 apps**, **104 fichiers de migration**, **124 fichiers de test** sous `tests/`, **~1437 fonctions `test_*`** (ordre de grandeur, non recompté par exécution), **30 templates apps + 5 globaux**, **4 rôles RBAC**, **17 chemins OpenAPI**.
- **Suite de tests non rejouée en Mission 1** (interdiction de modifier + arbre déjà sale + risque d'artefacts) ; chiffres cités = **audit antérieur interne**. `NON VÉRIFIABLE` (rejouage complet non fait ici). Recommandation §21.

---

## 4. Architecture générale

### 4.1 Position dans la cible

SYGET est une **application Django autonome** (serveur-rendu + API JSON + admin Unfold), **pas reconstruite** : l'objectif mission est de la faire devenir le **système unique des emplois du temps** tout en **préservant intégralement ses menus, sous-menus, fonctionnalités, règles métier, algorithmes et workflows**. Voir `MATRICE_REMPLACEMENT...` (Mission 2) pour la correspondance avec GET INJS. L'architecture cible SYGET↔INJS-LMD↔Présences QR est traitée en **Mission 3 (doc 5-7)** ; ici on **décrit l'existant**.

### 4.2 Pile technique (faits vérifiés)

| Couche | Technologie | Preuve |
|---|---|---|
| Langage | **Python 3.15.2** (venv réel) ; cible déclarée **3.12** ; image Docker `python:3.12-slim` ; CI 3.12 | `.venv/bin/python --version`, `pyproject.toml`, `Dockerfile`, `.github/workflows/CI.yml` |
| Framework | **Django 5.2.20** (`Django>=4.2,<6.0`) ; **pas de DRF** | `requirements.txt`, `.venv`, `config/settings.py` |
| Admin | **django-unfold 0.111.0** (`unfold*`, `UnfoldModelAdmin`, `shared.admin.AdminModelAdmin`, `UNFOLD` settings) | `INSTALLED_APPS`, `shared/admin.py`, `config/admin.py`, `requirements.txt` |
| Base | **SQLite** dev/test (`test.sqlite3`, `DJANGO_USE_SQLITE`, `DJANGO_SQLITE_PATH`) ; **PostgreSQL** prod (`POSTGRES_*`/`DB_*`, `CONN_MAX_AGE=60`, `psycopg2-binary`) ; PG16 CI jetable | `config/settings.py`, `scripts/tests_postgres_jetable.sh`, `tests/settings_postgres_jetable.py`, `docker-compose.yml` |
| Frontend SYGET | **Django server-rendered + Bootstrap 5.3.3 + Bootstrap Icons + HTMX 2.0.4 + flatpickr** (CDN, sans SRI/fallback) + JS `static/js` | `templates/base.html`, `static/`, `docs` |
| API | **JSON manuel `JsonResponse`, pas DRF** ; `@transaction.atomic` + `select_for_update` ; `_json_body` + `profondeur_json_excessive` (≤64) | `config/api_views.py`, `apps/injs_lmd/api_views.py`, `shared/utils/json_limites.py` |
| Sécurité | `SecurityMiddleware`, `CsrfViewMiddleware`, `XFrameOptionsMiddleware`, `AuthenticationMiddleware`, `SessionMiddleware`, `CommonMiddleware`, `MessageMiddleware`, CSRF, RBAC, `hmac.compare_digest`, HMAC-SHA256 | `config/settings.py`, `apps/injs_lmd/api_views.py`, `apps/injs_lmd/services/sync_presences.py` |
| Auth | **`django.contrib.auth` + sessions** ; **pas d'OIDC/SSO** | `requirements.txt`, `config/settings.py`, `config/urls.py`, grep `allauth\|oidc\|saml\|oauth` = vide |
| i18n/fuseau | `fr-fr`, `USE_I18N`, `USE_TZ`, `TIME_ZONE` défaut **Europe/Paris** (`DJANGO_TIME_ZONE` ; recommandé `Africa/Abidjan`) | `config/settings.py` |
| Serveur prod | **gunicorn `config.wsgi:application` 3 workers timeout 600** ; `python:3.12-slim` ; `USER appuser` ; `EXPOSE 8000` | `Dockerfile`, `docker-compose.yml` |
| Packaging | `requirements.txt` (**non pinné strict**, sauf `Django>=4.2,<6.0`) ; `pyproject.toml` ; **pas de lockfile** | `requirements.txt`, `pyproject.toml` |
| QA | **pytest + pytest-django + pytest-cov + factory_boy** ; `ruff` `black` ; `--cov-fail-under=50` ; PG jetable | `pyproject.toml`, `tests/`, `scripts/tests_postgres_jetable.sh`, `.github/workflows/CI.yml` |

### 4.3 Middleware (ordre)

`SecurityMiddleware` → `SessionMiddleware` → `CommonMiddleware` → `CsrfViewMiddleware` → `AuthenticationMiddleware` → `MessageMiddleware` → `XFrameOptionsMiddleware`. Optionnels : `config.preview_middleware.PartitionedIframeCookiesMiddleware` en tête si `DJANGO_IFRAME_COOKIES`. `CSRF_FAILURE_VIEW="config.views.csrf_failure_redirect"`. **Pas** `LoginRequiredMiddleware` global. `handler404`. `LOGGING` prod. (`config/settings.py`.)

### 4.4 Context processors

`django.template.context_processors.debug`, `.request`, `django.contrib.auth.context_processors.auth`, `django.contrib.messages.context_processors.messages`, **`shared.context_processors.perimetre_utilisateur`**. `perimetre_utilisateur` renvoie `perimetre_gestionnaire_limite` + `perimetre_gestionnaire_message` (scope RBAC, `shared.formations_scope`). **Aucun constructeur de menus**. (`config/settings.py`, `shared/context_processors.py`.)

### 4.5 Flux requête (web)

`manage.py`/`wsgi` → settings (`DJANGO_PRODUCTION`, SQLite/PG) → `config.urls` → `root_redirect`/`home` → `RoleProtectedMixin` (`LoginRequiredMixin`+`PermissionRequiredMixin`, `raise_exception`) → **scope RBAC** (`shared.formations_scope`, `apps.injs_lmd.scope`) → `forms` validation → **`@transaction.atomic` + `select_for_update`** → `services` (`apps.seances.services`, `apps.seances.planning.*`, `apps.injs_lmd.services.*`) → `repositories` (`apps.seances.repositories`, `shared.repositories`) → Django ORM → **SQLite/PostgreSQL** → `templates` (server-rendered + HTMX) / `JsonResponse`. `PlanningAuditLog` + `SeancePublicationRegistry` + `SyncOutboxEvent` tracent publications. (Vérifié par lecture `apps/seances/views.py`, `apps/seances/services.py`, `apps/injs_lmd/services/sync_presences.py`.)

---

## 5. Applications Django

**8 apps** installées (`INSTALLED_APPS`, `config/settings.py`) + app projet `config`. `shared` non installée. Détail modèles §6.

| App | Label | Verbose name | `app_name` | Responsabilité (d'après code) | `ready()` |
|---|---|---|---|---|---|
| `apps.parametrage` | `parametrage` | Paramétrage | `parametrage` | Paramétrage planning : `Site`, `Batiment`, `Salle`, `JourFerie`, `Vague`, `Grade`, `ParametreGeneral`, `ParametreFormation`, `ModuleTypeFormation*`, `PeriodeDisponibiliteSite`, `Salle`... + CRUD salles/types | — |
| `apps.referentiels` | `referentiels` | Référentiels | `referentiels` | `Specialite`, `TypeFormation`, `Module` ; CRUD modules/types | — |
| `apps.formations` | `formations` | Formations | `formations` | `Formation`, `FormationPeriode`, `FormationModule`, `Formateur`, `AffectationFormateurGroupe`, `ResponsableUnitePedagogique`, `Inscription` ; CRUD + RUP + inscriptions + exports + affectations formateur | — |
| `apps.auditeurs` | `auditeurs` | Étudiants | `auditeurs` | `Auditeur` ; CRUD + import CSV/XLSX + rapport | — |
| `apps.groupes` | `groupes` | Groupes | `groupes` | `Groupe`, `GroupeAuditeur`, `ConfigGroupe`, `JourCours` ; groupes auto, normalisation, homologues, report, régénération, membres, config | — |
| `apps.seances` | `seances` | Séances | `seances` | `Seance`, `PlanningAuditLog`, `PlanningRun` ; **moteur de génération** `services`+`planning/*`, conflits `conflicts`+`overlap`, CRUD séances, exports CSV/XLSX/PDF/ZIP/DOCX, audit, chevauchements | — |
| `apps.simulation` | `simulation` | Simulation (outil de dimensionnement) | `simulation` | `ScenarioSimulation` ; dimensionnement pré-génération + scénarios ; **chemin distinct du moteur `apps.seances`** | — |
| `apps.injs_lmd` | `injs_lmd` | Référentiels INJS-LMD & Synchronisation Présences QR | `injs_lmd` | Référentiels LMD miroirs, `ExternalEntityMapping`, profils, `IndisponibiliteFormateur`, **`SeancePublicationRegistry`**, **`SyncOutboxEvent`**, **`Outbox*`**, interop `/api/interop/`, sync INJS-LMD, import référentiel, reprise outbox | **import `apps.injs_lmd.signals`** |
| `config` | `config_app` | (projet) | — | settings, urls, admin Unfold, `HomeView`, `custom_404`, `csrf_failure_redirect`, API base, livrables, `seed_roles`, `creer_compte_demo`, `auth_db`, `resync_*`, `PartitionedIframeCookiesMiddleware`, `cursor_agent_logger` | **start logger** + import `config.admin` |

`unfold`, `unfold.contrib.filters/forms/inlines`, `django.contrib.admin/auth/contenttypes/sessions/messages/staticfiles` également installées. **`DEFAULT_AUTO_FIELD=BigAutoField`.** `LANGUAGE_CODE=fr-fr`. (`config/settings.py`, `apps/<app>/apps.py`.)

---

## 6. Modèles (60 concrets) et relations

**Vérifié par introspection Django.** Aucun `models_*.py`. `db_table` par défaut sauf `gi_*` côté GET INJS (autre app). Voir aussi §4 audit `04_AUDIT_BASE_DONNEES.md`. **Anomalies intégrité §16.**

### 6.1 apps.parametrage (11 + mixin abstrait `ParametresPlanificationMixin`)

| Modèle | Champs clés | Relations / contraintes |
|---|---|---|
| `Grade` | `libelle`, `ordre`, `actif` | — |
| `Vague` | — | (référentiel) |
| `Site` | `nom`, `actif`, `adresse`... | parent `Site`, `PeriodeDisponibiliteSite`, `Batiment` |
| `PeriodeDisponibiliteSite` | `site`, dates, dispo | → `Site` |
| `Batiment` | `site`, `nom`, `actif` | → `Site` |
| `Salle` | `nom`, `capacite_max`, `site`, `batiment`, `actif`, `type`, `salle`... | → `Site`,`Batiment` ; **`SET_NULL`** séances |
| `JourFerie` | date, libelle | — |
| `ParametreGeneral` | **singleton pk=1** + `get()` + `marge_simulation_pct` + mixin | `ParametresPlanificationMixin` |
| `ParametreFormation` | `formation` OneToOne + mixin + `get_for_formation` + `creer_depuis_generaux` + `copier_parametres_planification` | → `formations.Formation` |
| `ModuleTypeFormation` | `type_formation`, `module`, `niveau`... | → `referentiels.TypeFormation`,`referentiels.Module`,`NiveauRef` |
| `ModuleTypeFormationNiveau` | `module_type_formation`, `niveau_ref`, `semestre_ref`, `ordre`... | → `NiveauRef`,`SemestreRef` |
`ParametresPlanificationMixin` (abstrait, ~18 champs : `max_auditeurs_groupe_defaut`, `groupes_auto_mixage_grades`, `matin/soir_heure_*`, `jours_defaut`, `duree_seance_defaut_minutes`, `max_seances_par_jour_defaut`, `mode_repartition`, `max_seances_module_par_jour`, `max_seances_module_par_semaine`, `intervalle_min_jours_module`, `max_salles_simultanees_module`, `tolerance_capacite_salle`, `verrouiller_salle_groupe_formation`, `repartir_reliquat_sur_seances`, `poids_score_*`, `PARAMETRES_PLANIFICATION_FIELD_NAMES`, `get_parametres_pour_formation`). (`apps/parametrage/models.py`.)

### 6.2 apps.referentiels (3)

`Specialite`, `TypeFormation`, `Module`(`titre`, `actif`, `specialite`→`Specialite`). CRUD modules/types. (`apps/referentiels/models.py`.)

### 6.3 apps.formations (7)

| Modèle | Champs clés | Relations / contraintes |
|---|---|---|
| `Formation` | `type_formation`, `intitule`, `vague`, `date_debut`, `date_fin`, `planning_union_sites_programme`, `rythme_mensuel`, `responsable`→User, `created_at` | **`CASCADE`** groupes/séances via `Groupe`/`Seance` ; **PROTECT** `SeancePublicationRegistry` ; `responsable` |
| `FormationPeriode` | `formation`, `libelle`, dates, `rythme_mensuel`, `ordre` | → `Formation` |
| `FormationModule` | `formation`, `periode`, `module`, `volume_horaire`, `grade_cible`, `creneau_mode`, `mode_repartition`, `site/batiment/salle`, `formateur_*`, `date_debut`, `date_fin` | → `Formation`,`FormationPeriode`,`Module` |
| `Formateur` | `numero`, `nom`, `prenom`, `email`, `telephone`, `organisation`, `specialites` M2M→`Specialite` | ← `AffectationFormateurGroupe`, `Seance.formateur_referentiel` **`SET_NULL`**, `IndisponibiliteFormateur`, `FormateurProfilLMD` |
| `AffectationFormateurGroupe` | `groupe`, `module`, `formateur` | → `Groupe`,`Module`,`Formateur` |
| `ResponsableUnitePedagogique` | `user` OneToOne→User, `module` | → `Module` |
| `Inscription` | `formation`, `formation_module`, `auditeur`, `date_inscription` | → `Formation`,`FormationModule`,`Auditeur` |
**Anomalie audit antérieur (non re-vérifiée dynamiquement) :** `FormationModule.volume_horaire` remis à zéro / `formateur_*` effacé / `planning_union` sans effet / `FormationModuleDelete` sans protection publication / modifications après publication sans `verifier_seance_modifiable`. `formateur` sans vérif horaire ; séance sans enseignant possible. Voir §18 + `AUDIT-SYGET/11`.

### 6.4 apps.auditeurs (1)

`Auditeur` : `matricule`(30), `nom`, `prenom`, `genre`(M/F), `date_naissance`, `lieu_naissance`, `telephone_1`, `telephone_2`, `type_concours`, `libelle_concours`, `categorie`, `grade`, `email`, `created_at`. **PII.** Import CSV/XLSX. Relations ← `GroupeAuditeur`, `Inscription`, `AuditeurProfilLMD`. (`apps/auditeurs/models.py`.)

### 6.5 apps.groupes (4)

| Modèle | Champs clés | Relations |
|---|---|---|
| `Groupe` | `formation`, `nom`, `max_auditeurs`, `rythme_mensuel`, `created_at` | → `Formation` (**CASCADE**) ; `Seance.groupe` **CASCADE** ; `PROTECT` registre ; `signals` anti-suppression |
| `GroupeAuditeur` | `groupe`, `auditeur` | → `Groupe`,`Auditeur` |
| `ConfigGroupe` | `groupe` OneToOne, `matin_*`, `soir_*`, `jours_defaut`... | → `Groupe` |
| `JourCours` | `groupe`, `jour`(0-6) | → `Groupe` |

### 6.6 apps.seances (3)

**`Seance`** : `groupe`→Groupe **CASCADE** ; `module`→Module **PROTECT** ; `site_nom`, `batiment_nom`, `salle_nom`, `salle`→Salle **SET_NULL** ; `formateur_nom`, `formateur_prenom`, `formateur_numero`, `formateur_email`, `formateur_telephone`, `formateur_organisation` ; `formateur_referentiel`→Formateur **SET_NULL** ; `date`, `heure_debut`, `heure_fin`, `duree_minutes` (PositiveInteger ≥1, **calculé**, **pas contrainte DB** `end-start`) ; `created_at`. Props `duree_heures`, `formateur_libelle`. **Pas d'UUID sur `Seance`. Pas de statut. Pas d'`ExclusionConstraint` anti-chevauchement. Pas `CHECK`.** (`apps/seances/models.py`.)
**`PlanningAuditLog`** : `actor`→User SET_NULL, `action`(GENERATE/EXPORT/CREATE/UPDATE/DELETE), `groupe`, `seance`, `details` JSON, `created_at`. (`apps/seances/models.py`.)
**`PlanningRun`** : `formation`, `actor`, `mode`, `statut`(running/done/error), `synthese`, `groupes`, `created_at`, `finished_at`. (`apps/seances/models.py`.)
**`PATCH_ALLOWED_FIELDS`** = `date, heure_debut, heure_fin, site_nom, batiment_nom, salle_nom, formateur_nom, formateur_prenom, formateur_numero, formateur_email` ; `valider_patch_seance`. (`apps/seances/api_validation.py`.)
**`SeanceRepository`** (`apps/seances/repositories.py`), `SeanceForm` (`apps/seances/forms.py`).

### 6.7 apps.simulation (1)

`ScenarioSimulation` : `auteur`→User, `libelle`, `payload`, `marge_pct`, `created_at`, `updated_at`. **Moteur séparé** du `apps.seances.planning`. (`apps/simulation/models.py`.)

### 6.8 apps.injs_lmd (30) — interop & référentiels LMD

**Référentiels miroirs (11) :** `AnneeAcademiqueRef`, `EcoleRef`, `MentionRef`, `FiliereRef`, `NiveauRef`, `SemestreRef`, `ParcoursRef`, `FamilleModuleRef`, `MaquetteLMDRef`, `UniteEnseignementRef`, `ECUERef`.
**Mapping non destructif :** `ExternalEntityMapping` (`entity_type` `EntityType` 20 valeurs ; `source_system` `REFERENTIEL_OFFICIEL_INJS`/`INJS_LMD`/`PRESENCES_QR` ; `syget_id`,`external_id`,`external_uuid`,`code_metier`,`metadata`,`synced_at` ; **2 contraintes uniques**). 
**Profils non destructifs (7) :** `FormationProfilLMD`, `PeriodeProfilLMD`, `FormationModuleProfilLMD`, `GroupeProfilLMD`, `AuditeurProfilLMD`, `FormateurProfilLMD`, `SalleProfilINJS`.
**`IndisponibiliteFormateur`** : `formateur`, dates, heures, `motif`, `actif`. (`apps/injs_lmd/models.py`.)
**`SeancePublicationRegistry`** : `seance_uuid` UUID unique ; `seance` OneToOne **SET_NULL** ; `formation` **PROTECT** ; `groupe_principal` **PROTECT** ; `groupes_mutualises` M2M ; `module`,`ue`,`ecue` ; `type_seance` ; `cle_logique` ; **`statut` `BROUILLON/PUBLIEE/MODIFIEE/DEPUBLIEE/ANNULEE/CLOTUREE`** ; **`etat_pointage` `AUCUN/OUVERTE_EN_COURS/DEJA_POINTEE/CLOTUREE`** ; `nb_pointages_signales` ; `quarantaine_pointage_at` ; `version` ; `est_publiee_au_moins_une_fois` ; `motif_annulation` ; `seance_origine` self ; **snapshots** ; `dernier_payload` ; `published_at/by` ; `updated_at/created_at`. Props `est_en_quarantaine`, `est_protegee_hors_quarantaine`, `est_verrouillee_par_pointage`. (`apps/injs_lmd/models.py`.)
**`SyncOutboxEvent`** : `event_uuid`, `idempotency_key` unique(140), `registre`→Registry **CASCADE**, `event_type` `SEANCE_PUBLIEE/MODIFIEE/DEPUBLIEE/ANNULEE/REPROGRAMMEE/CLOTUREE`, `seance_version`, `payload`, `statut_livraison` `PENDING/DELIVERED/FAILED`, `tentatives`, `code_http_dernier`, `derniere_erreur`, `consomme_par_pull`, `delivered_at`, `next_retry_at`, `created_at`. (`apps/injs_lmd/models.py`.)
**`NotificationPointageEnQuarantaine`**, **`InstantaneAttendusSeance`**. (`apps/injs_lmd/models.py`.)
**Outbox v1 inerte (`INTEROP_REPRISE_OUTBOX_ACTIVE`, défaut off) :** `OutboxConsommateur`, `OutboxLivraison`, `OutboxAnomalie`. **Prototypes :** `ConsommateurOutboxPrototype`, `ReceptionOutboxPrototype`, `BailOutboxPrototype`. (`apps/injs_lmd/models.py`.)
**`apps.seances` n'a aucun modèle SyncOutbox*.** 
`signals.py` (`pre_delete`,`m2m_changed`) : `empecher_suppression_groupe_avec_registre`, `empecher_suppression_seance_enregistree`, `empecher_suppression_salle_avec_registre`, `empecher_suppression_formateur_avec_registre`, `empecher_mutualisation_seance_protegee`. (`apps/injs_lmd/signals.py`.)

---

## 7. Migrations

| App | Nb fichiers `NNNN_*.py` | Note |
|---|---|---|
| `apps.parametrage` | 25 | |
| `apps.formations` | 40 | |
| `apps.referentiels` | 7 | |
| `apps.auditeurs` | 5 | |
| `apps.groupes` | 4 | |
| `apps.seances` | 11 | séances + planning |
| `apps.simulation` | 1 | |
| `apps.injs_lmd` | 11 | `0009`/`0010`+ interop ; **reverse `noop` / troncature** signalés |
| **Total** | **104** | **vérifié `find apps -path '*/migrations/0*.py' | wc -l`** |

- `DEFAULT_AUTO_FIELD=BigAutoField`. Audit antérieur : **cohérence modèles↔migrations↔base propre**, `makemigrations --check` propre, `PRAGMA foreign_key_check` vide, **mais très peu `CHECK`, pas d'`ExclusionConstraint`, pas d'unicité stricte `Seance`**. (`AUDIT-SYGET/04`.) Caractéristique de conception Django de ce projet :absence de CHECK DB et pas d'`ExclusionConstraint` n'a **pas été introduite par l'audit** ; elle s'inscrit dans le design initial visible dans les modèles `apps/seances/models.py` (`duree_minutes` calculé, pas de CHECK DB) et `apps/injs_lmd/models.py`. **NON VÉRIFIABLE** ici sans rejouer `makemigrations --check` + `migrate` sur PG sans altérer le schéma existant.
- **Audit antérieur signale `reverse noop`, `injs_lmd/0009` reverse troncature, `RemoveField/RemoveConstraint/DeleteModel/AlterField/RunPython`, `conversion_niveaux`, `unique_together=set()`** (`AUDIT-SYGET/04`,`11`). 
- **Contradiction :** audit antérieur `00` annonce **122 migrations**, ce checkout a **104**. Voir §2/§16.
- **Recommandation (non appliquée) :** ajouter `CHECK` + `ExclusionConstraint`, unicité, **migration additive** pour la remplacement (Mission 5 doc 11), **backup + restauration testée** avant `migrate`. **Aucune migration créée en Mission 1.**

---

## 8. Vues (127 classes incl. mixins ; ~commandes)

**Toutes class-based `django.views.View`** ; `RoleProtectedMixin` (`LoginRequiredMixin`,`PermissionRequiredMixin`, `raise_exception`). `config.api_views`/`apps.injs_lmd.api_views` classes API. Aucune vue fonction DRF. Détail route↔vue §9. `PERM_VIEW_SEANCE="seances.view_seance"`, `PERM_CHANGE_SEANCE="seances.change_seance"`. `ROLE_ADMIN="ADMIN_EDT"`, `ROLE_GESTIONNAIRE="GESTIONNAIRE_EDT"`, `ROLE_DIRECTION="DIRECTION_EDT"`. `HistoriqueInteropLectureSeuleAdmin`. Séances `PlanningReadAccessMixin`/`PlanningWriteAccessMixin`. 

**Fonctionnalités réellement opérationnelles (couche présente + service + permission) vs UI-only/non-opérationnelle :** la couche applicative est riche ; **audit antérieur signale « beaucoup d'UI opérationnelle non opérationnelle en backend »**, validation partielle/asymétrique, scénarios partiels, champs LMD admin-only, `GET` qui écrit, suppressions silencieuses, HTTP 500, `FormationModuleAddView`, `SeancePreviewView`, `MembreAddView`, `RupAffectationFormateurView`, `FormationModule*`/`modifier_periode` après publication, `apps/simulation` divergence, `reprogrammer_seance_annulee` sans route, `salle_fixe_module`, etc. **Ces points sont des anomalies §18**, pas des fonctionnalités à conserver en l'état. `manage.py check` passe. **Le caractère runtime « opérationnel » n'est pas prouvé en Mission 1** (suite non rejouée). Statut global : **CONFORME AVEC RÉSERVES**.

---

## 9. URLs

`ROOT_URLCONF=config.urls`, `handler404`. `root_redirect`. Préfixes `config/urls.py` :

`""`→root_redirect ; `accueil/`→HomeView ; `livrables/`+`livrables/telecharger/<slug>/` ; `admin/` ; `login/`,`logout/` ; `parametrage/`, `referentiels/`, `formations/`, `auditeurs/`, `groupes/`, `seances/`, `simulation/`, `injs-lmd/` ; **`api/interop/`** ; **`api/formations/`** ; **`api/formations/<int:pk>/seances/`** ; **`api/seances/<int:pk>/`** ; **`api/openapi.yaml`**. `app_name` namespacé. **interop monté deux fois** `/api/interop/` + `/injs-lmd/api/`. `/livrables/` exposé (**anomalie sécurité**). 

Routes apps (extraits vérifiés `apps/<app>/urls.py`) :
- **auditeurs** : `""`,`create/`,`import/`,`import/rapport/`,`<int:pk>/`,`<int:pk>/update/`,`<int:pk>/delete/`.
- **formations** : `""`,`formateurs/`,`formateurs/import/`,`create/`,`<int:pk>/`,`<int:pk>/up/`,`.../groupe/<int:groupe_pk>/module/<int:module_pk>/affectation/`,`<int:pk>/export/auditeurs/`,`<int:pk>/edit/`,`<int:pk>/delete/`,`.../periodes/`,`.../modules/`,`.../inscriptions/`,`<int:pk>/inscriptions/copier/`,`rup/`.
- **groupes** : `formation/<int:formation_pk>/...`,`<int:groupe_pk>/config/`,`.../membres/`,`.../export/auditeurs/`, normalisation/regeneration.
- **parametrage** : ~46 (`types/`,`grades/`,`vagues/`,`sites/`,`batiments/`,`salles/`,`periodes-disponibilite-sites/`,`parametres-*`,`jours-feries/`,`modules/`,`modules/associer/`,`modules/associations...`).
- **referentiels** : `modules/`,`types/`.
- **seances** : `audit/`,`chevauchements/`,`formation/<int:formation_pk>/export*`,`groupe/<int:groupe_pk>/`,`groupe/<int:groupe_pk>/create/`,`<int:pk>/update/`,`<int:pk>/delete/`, exports PDF/ZIP/DOCX (§9.1).
- **simulation** : `""`,`formation/<int:formation_id>/chiffres/`,`formations/search/`,`scenarios/save/`,`scenarios/<int:pk>/delete/`.
- **injs_lmd** : `referentiel/`,`synchronisation/`,`formations/<int:formation_pk>/qualification-lmd/`,`formateurs/...indisponibilites...`, + `api/` interop + UI (§9.2).

### 9.1 apps.seances `/seances/` (`apps/seances/urls.py`, `app_name=seances`)

`audit/`(audit_list) ; `chevauchements/` ; `formation/<int:formation_pk>/export/`,`export-pdf/`,`export-pdf-zip/`,`export-zip/`,`module/<int:module_pk>/synthese-docx/` ; `groupe/<int:groupe_pk>/`,`preview-htmx/`,`export/`,`export-pdf/`,`module/<int:module_pk>/synthese-docx/`,`create/` ; `<int:pk>/update/`,`<int:pk>/delete/`. Exports `ExportSeancesService`,`ExportPlanningPDFService`,`SyntheseUPDocxService`,`detecter_chevauchements`,`detecter_conflits_planning`,`PlanningService`. (`apps/seances/urls.py`.)

### 9.2 API (`config/api_views.py`, `apps/injs_lmd`)

**Base :** `GET /api/formations/`, `GET /api/formations/<pk>/seances/`, `GET/PATCH /api/seances/<pk>/`, `GET /api/openapi.yaml`. **PATCH** session `seances.change_seance` + CSRF + scope + `SELECT FOR UPDATE` + `verifier_seance_modifiable` + `_empreinte_metier_seance` + `enregistrer_modification_seance` + `valider_patch_seance` ; recalc `duree_minutes` ; relink `salle`/`formateur` ; `LectureInteropConflit`/`SeanceVerrouilleeError`→**409** ; JSON profondeur ≤64 ; `transaction.atomic`.
**Interop `/api/interop/`** (auth session `seances.view_seance`/`change_seance` **ou** `SYGET_INTEROP_API_TOKEN` `Bearer`/`X-Interop-Token`, `hmac.compare_digest` ; `_ControleCsrfInterop` ; `apps/injs_lmd/scope.py`) :

| Route | Vue | Note |
|---|---|---|
| `GET referentiel-injs/` | `InteropReferentielSummaryAPIView` | référentiels |
| `GET seances/` | `InteropSeancesListAPIView` | liste |
| `GET seances/<uuid>/` | `InteropSeanceDetailAPIView` | détail |
| `GET seances/<uuid>/etudiants-attendus/` | `InteropSeanceAttendusAPIView` | `InstantaneAttendusSeance`, `LectureInteropConflit`→409 |
| `POST seances/<uuid>/notifier-pointage/` | `InteropNotifierPointageAPIView` | callback Présences QR ; `_InteropEcritureAPIView` ; `PointageEnQuarantaine`...→409 ; `verrouiller_registre_session` |
| `POST seances/<uuid>/depublier/` | `InteropDepublierSeanceAPIView` | `depublier_seance` |
| `POST seances/syget/<int:pk>/publier/` | `InteropPublierSeanceAPIView` | `publier_seance`, `exiger_seances_pour_session`, `registres_autorises_pour_seances` |
| `POST groupes/<int:pk>/publier/` | `InteropPublierGroupeAPIView` | `publier_planning_groupe`, `preparer_regeneration_groupe`, `reconcilier_registres_apres_regeneration` |
| `GET evenements/?apres=&non_consommes=1` | `InteropEvenementsListAPIView` | curseur ; `premiere_barriere_quarantaine_outbox` ; max 300 ; `_reponse_outbox_suspendue`→409 |
| `POST evenements/<int:id>/acquitter/` | `InteropEvenementAcquitterAPIView` | `consomme_par_pull=DELIVERED`, `SELECT FOR UPDATE` |
| `POST outbox/livrer/` | `InteropFlushOutboxAPIView` | `livrer_evenements_outbox_vers_presences_qr` ; `InteropConfigurationError`→503 ; `InteropTransactionLivraisonError`→409 |
| `GET reprise/evenements/?consommateur=&limite=` | `InteropRepriseEvenementsAPIView` | **Reprise Outbox v1 inerte** ; `INTEROP_REPRISE_OUTBOX_ACTIVE`,`INTEROP_REPRISE_CONSOMMATEURS`,`consommateur_pour_api`,`revendiquer` ; 204/503/409 ; `LIMITE_PAGE_DEFAUT=100`, max `INTEROP_REPRISE_LIMITE_MAX=300` |
| `POST reprise/evenements/<uuid>/accuse/` | `InteropRepriseAccuseAPIView` | `accuser`,`etat=APPLIQUE/REJETE`,`generation`,`GenerationPerimee`→409,`EtatIncoherent`→422,`ConsommateurRefuse`→403 |
**UI duplicatas injs_lmd :** `PublierPlanningGroupeUIView`,`PublierSeanceUIView`,`DepublierSeanceUIView`,`RelancerOutboxUIView`,`SyncPresencesDashboardView`,... 
**`docs/openapi.yaml`** `openapi 3.0.3`, `sessionAuth`, `interopBearer`, `X-Interop-Token`, **17 chemins**. **Pas DRF / pas génération auto.** `LoginRequiredMixin`. (`apps/injs_lmd/api_views.py`,`interop_urls.py`,`docs/openapi.yaml`,`tests/test_openapi.py`.)

**Service Présences QR :** `PRESENCES_QR_WEBHOOK_URL` (HTTPS, vide⇒pull), `PRESENCES_QR_WEBHOOK_SECRET`, `livrer_evenements_outbox_vers_presences_qr`, `X-Idempotency-Key`, `X-SYGET-Event-Type`, **`X-SYGET-Signature sha256=<hmac-sha256>`**, `no outer transaction`, backoff `min(60,2**min(tentatives,5))`, timeout 10, `no redirect`, `SELECT FOR UPDATE`, quarantaine. (`apps/injs_lmd/services/sync_presences.py`.)
**INJS-LMD :** `INJS_LMD_BASE_URL`,`INJS_LMD_API_TOKEN`, `INJSLMDConnectorClient`, `_default_fetch` timeout 15, **`api_token` lu mais pas injecté en header sortant (à confirmer)**, `ReconciliationINJSError`, `reconcilier_etudiants`, `importer_referentiel_officiel_injs`, `@transaction.atomic`. (`apps/injs_lmd/services/injs_connector.py`,`importer.py`.)

---

## 10. Templates

**Global `templates/`** : `base.html`, `404.html`, `home/index.html`, `livrables/index.html`, `registration/login.html`. **Per app (30)** : auditeurs 4 (`list`,`detail`,`form`,`import`), formations 9, groupes 3, injs_lmd 3, parametrage 1 (`index`, large SPA-like), referentiels 2, seances 5 (incl `_preview_htmx`,`export`), simulation 3. **Partials** `{% include %}` : simulation `_formation_block/_resultat_formation`, seances `_preview_htmx`. **Pas `menus/`.** `{% extends "base.html" %}`. CDN Bootstrap/flatpickr **sans SRI**. `alert-error` **non stylé**, `form.errors`, `non_field_errors`, `form` dans `<tr>`, `requestSubmit()` (audit antérieur). `TIME_ZONE Europe/Paris` vs INJS Abidjan. `static/js` **JS mort** `horaires.js`,`wizard.js`,jQuery. **non-template menu artefacts** `livrables_syget/04_export_menus*`. (`templates/`,`apps/*/templates/`,`config/settings.py`.)

---

## 11. Menus (audit Mission 1 ; inventaire exhaustif = Mission 2 doc 3)

**Sidebar `templates/base.html`** (`.app-shell>.app-sidebar`, `{% block %}` `nav_*`, `user.is_authenticated`, perms) :

1. **Accueil** → `{% url 'home' %}` (`nav_home`)
2. **Formations** → `formations:list` (`perms.formations.view_formation`, `nav_formations`)
3. **Étudiants** → `auditeurs:list` (`perms.auditeurs.view_auditeur`, `nav_auditeurs`)
4. **Enseignants** → `formations:formateurs_list` (`perms.formations.view_formateur`, `nav_formateurs`)
5. **Paramétrage** → `parametrage:index` (`perms.parametrage.view_parametregeneral`, `nav_parametrage`)
6. **Simulation** → `simulation:index` (`perms.formations.view_formation`, `nav_simulation`)
7. **Administration** → `admin:index` (`user.is_staff`)
8. **Télécharger Livrables** → `livrables_index` (`nav_livrables`)
9. **Déconnexion** (form POST `{% url 'logout' %}`)
Brand « SYGET-INJS / INJS Abidjan » → `home`. **Aucun autre menu** ; **aucun `menus/`** ; sous-menus = liens internes dans templates apps + `block nav_*`. **Admin Unfold** `UNFOLD` + `show_all_applications`. **Aucun menu « GET INJS »** dans SYGET lui-même. **Aucune fonctionnalité omise n'est déclarée ici** ; complétude = Mission 2 (« Aucun menu ne doit être omis »).

**Fonctionnellement opérationnel vs anomalie :** menus rendus + permissions OK ; **anomalies menus signalées** : `/livrables/` public, `FormationModuleAddView`, `FormationRup`, dépendances CDN, `alert-error`, etc. → §18.

---

## 12. Workflows métier

### 12.1 Cycle de vie d'une séance (`apps.seances` + `apps.injs_lmd`)

- **Séance brute `seances.Seance`** : création manuelle `SeanceCreateView`, génération, update `SeanceUpdateView`, delete `SeanceDeleteView`, `PATCH /api/seances/<pk>/`, exports. **Pas de statut sur `Seance`.**
- **Publication (`SeancePublicationRegistry`)** : `BROUILLON → PUBLIEE → MODIFIEE → DEPUBLIEE/ANNULEE → CLOTUREE` ; `publier_seance`, `publier_planning_groupe`, `enregistrer_modification_seance`, `depublier_seance`, `annuler_ou_supprimer_seance`, `reprogrammer_seance_annulee`, `verifier_seance_modifiable`, `reconcilier_registres_apres_regeneration`, `preparer_regeneration_groupe`, `construire_payload_synchronisation`, `_empreinte_metier_seance`, `cle_logique`, `version`, `seance_origine`, `snapshot*`, `dernier_payload`, `Publier*UIView`. **`reprogrammer_seance_annulee` sans route** (audit antérieur P1). **Pointage** `etat_pointage`, `nb_pointages_signales`, `quarantaine_pointage_at`, `notifier_etat_pointage_depuis_presences_qr`, `NotificationPointageEnQuarantaine`, `InstantaneAttendusSeance`, **`CLOTUREE`** + `SEANCE_CLOTUREE`, `verrouiller_registre_session`, `est_verrouillee_par_pointage`. **`@transaction.atomic` + `select_for_update`.** `@verifier_seance_modifiable` **doit être revérifié après publication** (anomalie). (`apps/injs_lmd/services/sync_presences.py`,`apps/injs_lmd/models.py`.)
- **Verrouillage** : séances ouvertes/pointées/clôturées protégées ; `empecher_*` signaux ; `@csrf` ; `verifier_seance_modifiable`. 

### 12.2 Génération de planning (`apps.seances.services` + `apps.seances.planning`)

`PlanningService`, `services.py`, **`orchestrator.py`, `constraints.py`, `occupations.py`, `repartition.py`, `room_allocator.py`, `trainer_allocator.py`, `locations.py`, `diagnostics.py`**, `SeanceRepository`, `PlanningRun`, `PlanningAuditLog`. **Moteur glouton séquentiel déterministe + scoring local salle + répartition temporelle + reliquat** ; **pas CSP/CP-SAT, pas backtracking, pas optimum ; pas vérification finale bloquante** (`AUDIT-SYGET/03`). `best_effort` en prod ; **non atomique global** ; **non reproductible re-run** ; **concurrence non verrouillée**. `salle_fixe_module`, enseignant non simultané non garanti, `MAX_SEANCES_JOUR` erroné, `HORS_PLAGE` post-extension, `duree=0`, `not_before`. `PolitiqueContraintesSouples`... côté GET INJS. Voir §18 + `AUDIT-SYGET/03`. **CONFORME AVEC RÉSERVES / NON CONFORME pour exigence « contraintes dures garanties ».**

### 12.3 Conflits (`apps.seances.conflicts`, `overlap`, `api_validation`, `PlanningChevauchementsView`, `detecter_*`)

Conflit types riches ; **non bloquants** ; `CHEVAUCHEMENT_FORMATEUR`/`CHEVAUCHEMENT_GROUPE` absents ; `FORMATEUR_OCCUPE` absent ; `MAX_SEANCES_JOUR` par `(date,module,salle)` ; salle_id ; asymétrie `SeanceForm` vs `valider_patch`. `apps/seances/chevauchements/`. (`apps/seances/conflicts.py`,`overlap.py`,`forms.py`,`api_validation.py`,`AUDIT-SYGET/03`.) **NON CONFORME pour « conflit = bloquant ».**

### 12.4 Formations / groupes / inscriptions / RUP / formateurs

CRUD + `FormationPeriode` + `FormationModule` + `GroupeAutoGenerate`,`GroupeNormaliser`,`GroupeAssurerHomologues`,`GroupeReporter`,`GroupeRegenerer`,`Membre*`,`ConfigGroupe`,`JourCours`,`AffectationFormateurGroupe`,`ResponsableUnitePedagogique`,`RUP_EDT`,`Inscription*`,`InscriptionCopier`,`AuditeurImport`,`FormateursImport`,`Auditeur*`,`_appliquer_formateur_aux_seances`,`_affecter`,`reset`,`ajouter/retirer`,`desinscrire`,`InscriptionService`... + exports. **Anomalies audit antérieur** (`InscriptionService.inscrire`, `MembreAddView`, `RupAffectationFormateurView`, `_appliquer_formateur_aux_seances` sans recheck, `FormationModule*`, `FormationModuleAddView`, `FormationModuleDelete`, `CASCADE`/`SET_NULL`, `GroupeAuditeur`, `AuditeurImportView`, `InscriptionCopier`, `mode_repartition`, `JourFerie`, `ConfigGroupe`, `planning_union`...). §18.

### 12.5 Simulation

`apps.simulation` `ScenarioSimulation`, `SimulationView`, `FormationChiffres`, `FormationSearch`, `ScenarioSimulationSave/Delete`, `_scenarios_utilisateur`, `_charger_scenario_initial`, `marge_simulation_pct`, `ParametreGeneral`. **Chemin distinct du moteur `apps.seances`**, **non bloquant**, **divergence**, `apps/simulation`. `SimulationView`, `RupAffectation...`, etc. (`apps/simulation/`,`AUDIT-SYGET/03`.) **CONFORME AVEC RÉSERVES.**

### 12.6 Paramétrage & référentiels & étudiants

`ParametreGeneral`,`ParametreFormation`,`ParametresPlanificationMixin`,`copier_parametres_planification`,`get_parametres_pour_formation`,`mode_repartition`,`JourFerie`,`Vague`,`Site`,`Batiment`,`Salle`,`PeriodeDisponibiliteSite`,`Grade`,`ModuleTypeFormation*`,`Module`,`Specialite`,`TypeFormation`,`Auditeur`,`Groupe*`,`Inscription*`,`Affectation*`,`Formateur*`. **Champs LMD admin-only / non pilotants**, `IndisponibiliteFormateur` partiel→journée. §6/§18.

### 12.7 Interopérabilité & Outbox (voir §9.2 + `AUDIT_GET_INJS_APP.md` + Mission 3/4)

`SeancePublicationRegistry` + `SyncOutboxEvent` + `Outbox*` + `ExternalEntityMapping` + `NotificationPointageEnQuarantaine` + `InstantaneAttendusSeance`. **Transactional outbox + pull + push HMAC + acquittement + reprise inerte + quarantaine + barrières.** `sync INJS-LMD`. **Contradictions/limites §16/§18.**

---

## 13. Frontend SYGET

**Server-rendered Django + HTMX + Bootstrap.** `base.html`, blocks, partials, perms. **`apps/simulation` divergence.** `TIME_ZONE`, `alert-error`, CDN/SRI, `form` dans `<tr>`, `requestSubmit()`, JS mort `horaires.js`/`wizard.js`, jQuery, `table-responsive`, `aria`, `<button type>`, `CSRF`, `non_field_errors`, `_preview_htmx`, `module_form`, `export.html`, `SeancePreviewView`. **NON CONFORME a11y + CONFORME AVEC RÉSERVES fonctionnel.** (`AUDIT-SYGET/06`,`templates`,`static`.) **SYGET n'est pas une app React** ; le « Expert React » concerne **INJS LMD** et non SYGET. 

**Cible mission :** SYGET reste source unique EDT ; **Présences QR** distincte ; **INJS LMD** maître identités ; SYGET **conservé intégralement** (menus...), intégré via **API sécurisées**, pas par fusion UI imposée. `DJANGO_ALLOW_IFRAME`/`DJANGO_IFRAME_COOKIES` + `PartitionedIframeCookiesMiddleware` si intégration iframe. (Mission 3 doc 5.)

---

## 14. Sécurité

### 14.1 Authentification & autorisation

- **Auth Django session** ; `/login/`,`/logout/` ; `LOGIN_URL`,`LOGIN_REDIRECT_URL=/accueil/`,`LOGOUT_REDIRECT_URL`. `AUTH_PASSWORD_VALIDATORS` (4). **Pas OIDC/SSO/allauth/SAML**. `CsrfViewMiddleware`,`XFrameOptionsMiddleware`,`SecurityMiddleware`,`SessionMiddleware`. `DATA_UPLOAD_*`. `CSRF_FAILURE_VIEW`. `PartitionedIframeCookiesMiddleware`. 
- **RBAC `RoleProtectedMixin`** `permission_required`, `raise_exception`, 403, **4 groupes `seed_roles` : `ADMIN_EDT`, `DIRECTION_EDT`, `GESTIONNAIRE_EDT`, `RUP_EDT`**, superuser, `is_staff`, `view/add/change/delete`, **scope `shared.formations_scope` + `apps.injs_lmd.scope`**, `perimetre_utilisateur`. `@admin.register`, `Unfold`. `PATCH` re-check `seances.change_seance`, scope, CSRF, `SELECT FOR UPDATE`, `verifier_seance_modifiable`. **`reprogrammer_seance_annulee` sans route. `SeanceAdmin`.** `scope_idor`... 
- **Audit antérieur P0/P1 :** **2 IDOR** ; `RupAffectationFormateurView` scope ; `GroupeRegenererPlanningFormationView` scope ; `AuditeurImportView` ; `MembreAddView` ; `SeancePreviewView` ; `FormationModuleAddView` ; **`affecter_ou_deplacer_auditeur`** perte d'appartenance. **NON CONFORME (sécurité app interne, pour ces points).** Voir `AUDIT-SYGET/07`,`11`.
- **Comptes :** `seed_roles`, `creer_compte_demo` (refuse prod, `--je-confirme-recette`, `DEMO_MOT_DE_PASSE`≥10, ne pas afficher pwd), **`auth_db` `admin`/`admin`** sans garde prod (**P0** ; résidu config initiale non modifié par l'audit), **`DJANGO_SUPERUSER_PASSWORD`**, **secrets commités** (`DJANGO_SECRET_KEY`,`DATABASE_URL`,`POSTGRES_PASSWORD`,`QR_SECRET`,`postgres/postgres`), `.env.production` tracké, `.venv` tracké, `/livrables/` publics (**source+SQLite+PII**), `.dockerignore`, `COPY . .`, image non épinglée, `.tmp`,`logs`,`.coverage`,`test.sqlite3`. **NON CONFORME (P0)** pour l'état initial ; l'audit Mission 1 étant lecture seule, ces éléments n'ont **pas été introduits ni modifiés** mais font état de la configuration de départ. Audit `14` lot1 appliqué partiellement ; **non revérifié runtime.** 

### 14.2 Interopérabilité sécurisée

`SYGET_INTEROP_API_TOKEN` `hmac.compare_digest`, vide⇒pas de token, `Bearer`/`X-Interop-Token`, `_verifier_acces_interop`, `_ControleCsrfInterop`, `@csrf_exempt` re-validé, `OutboxConsommateur.jeton_hash`, `INTEROP_REPRISE_*`, **`verifier_isolement_interop`**, `GUIDE_SECURISATION_INTEROP.md`, `FICHE_PROTOCOL_LIVRAISON.md`, `ConsommateurRefuse`, `ConsommateurOutboxPrototype` **« ni authentification ni inscription opérationnelle »**. **Pas SSO.** `INJS_LMD_API_TOKEN` **lu pas injecté** (à confirmer). `PRESENCES_QR_WEBHOOK_*` HMAC-SHA256. `_json_body`≤64. **`seed_roles`/`auth_db`/`DJANGO_PRODUCTION`...** Prod `config/settings.py` `DJANGO_PRODUCTION=1`, `DJANGO_SECRET_KEY`, `ALLOWED_HOSTS`, `CSRF_TRUSTED_ORIGINS`, `SECURE_*`, `X_FRAME_OPTIONS=DENY`, `SECURE_PROXY_SSL_HEADER`, PG required, `CONN_MAX_AGE=60`. **CONFORME AVEC RÉSERVES (interop) / NON CONFORME (secrets/admin, P0).**

### 14.3 Chiffrement, injection, dépendances, conformité

- **SQL injection :** ORM Django + `.filter()`, `select_for_update`, **pas de raw SQL non paramétré** (audit `07`). **XSS :** `{{ }}` échappement + `|safe` contrôlé (non exhaustif). **CSRF :** robuste + interop. **Session :** `SESSION_COOKIE_HTTPONLY`, `SECURE`, `SameSite`, `SameSite=None`+`Secure` si iframe, `CSRF_COOKIE_HTTPONLY`, **`CSRF` runtime NON VÉRIFIABLE**. **CSV injection**, `X-Content-Type-Options`, `Referrer-Policy`, **CSP absent**, **SRI absent**, `X-Frame-Options`, **Rate limit / anti-bruteforce absent** (**LoginRequiredMixin global absent**), `LoginRequiredMixin` par vue. **Chiffrement au repos transport :** `SECURE_SSL_REDIRECT`,`HSTS`,PG TLS prod **NON VÉRIFIABLE** ; `USE_TZ`. **RLS PostgreSQL :** **non**. **PII** `Auditeur`,`PlanningAuditLog`,`SyncOutboxEvent`,`ExternalEntityMapping`,`snapshot`,`CSV/XLSX`,**`livrables`**,`test.sqlite3`,`logs`,`.tmp`,`dossier_trvx`,**Infos LMD**. **Aucune conformité RGPD/AUDIT prouvée.** (`AUDIT-SYGET/07`.)
- **Dépendances :** `requirements.txt` non pinné strict, **pas lockfile, pas `pip-audit`, CVE NON VÉRIFIABLE**. `ruff`,`black`. **`RemovedInDjango60Warning CheckConstraint.check`**. `Django>=4.2,<6.0`, Unfold `>=0.40`, Python 3.12 vs venv 3.15.2, PG 15 vs 16, image `python:3.12-slim`. 

**Statut sécurité global : NON CONFORME (P0 secrets + `auth_db` + `/livrables/` + `.env.production` + `.venv` + `.dockerignore` + IDOR + intégrité) + CONFORME AVEC RÉSERVES (interop + RBAC + prod flags conditionnels).** Recommandations Mission 5 + audit `12` lot1. 

---

## 15. Performance

- **ORM riche `select_related`/`prefetch_related`, `@transaction.atomic`,`select_for_update`.** **N+1 candidats** (`SeancePreviewView`, `FormateurIndisponibilites`, `build_groupe_list_context`, `FormationDetailView`, `SyncPresencesDashboard`, `FormationRup`, `Inscription*`,`Auditeur`,`simulation`,`injs_lmd`,`ReferentielINJS`, `Outbox*`...). **Pas cache `CACHES`, pas redis, pas `django-cache`.** **Pas pagination API complète** (`qs[:500]`,`[:N]`,`limit` partiel ; max outbox 300 ; `DATA_UPLOAD_MAX_NUMBER_FIELDS` 250000, `DATA_UPLOAD_MAX_MEMORY_SIZE` 10MB). **`CONN_MAX_AGE=60`.** **gunicorn 3 workers timeout 600.** `clearsessions` cron. **`DATA_UPLOAD_*`.** `pandas`,`openpyxl`,`reportlab`,`python-docx`. `_json_body`≤64. 
- **Moteur non scalable** : greedy + occupations re-scan + `not_before` DB + `most_common` + ordre formations + séquentiel + pas concurrence + `best_effort` + non reproductible. (`AUDIT-SYGET/03`,`08`.)
- **Pas `/health`, pas `HEALTHCHECK`, pas backup `pg_dump`/PITR, pas benchmarks mesurés** (100/1k/5k/10k/15k NON VÉRIFIABLE), `RemovedInDjango60Warning`, **PG concurrence runtime NON VÉRIFIABLE**, SQLite vs PG. **CONFORME AVEC RÉSERVES.** Recommandations §21 + `AUDIT-SYGET/08`,`12`. 

---

## 16. Contradictions identifiées (confrontation sources vs audit antérieur vs docs)

| # | Sujet | Source A | Source B | Statut |
|---|---|---|---|---|
| C1 | **Migrations** | `AUDIT-SYGET/00` : **122** | checkout réel : **104** `apps/*/migrations/0*.py` | CONFORME sources / contradiction doc |
| C2 | **Python** | `AUDIT-SYGET/00` : Python 3.12 ; `pyproject` `py312` ; Docker/CI 3.12 | venv réel **Python 3.15.2** ; Django 5.2.20 | NON VÉRIFIABLE runtime ; cible 3.12 |
| C3 | **Django version** | requirements `Django>=4.2,<6.0` ; `00` 5.2.20 | installé **5.2.20** ; non pinné → dérive CVE NON VÉRIFIABLE | CONFORME réel |
| C4 | **Unfold** | `requirements` `django-unfold>=0.40`, `00` `django-unfold` | installé **0.111.0** | CONFORME réel |
| C5 | **Nom projet** | `name epdtcpfae`, repo `epdtinjs-abj`, `SYGET`, `SYGET-INJS`, `SYGET-CPFAE`, `Emploi du temps INJS`, `EPDT`... | titre « SYGET-INJS » ; admin `SYGET` ; doc `epdtcpfae` | NON BLOQUANT, confusion naming |
| C6 | **Branche** | audit `epdtinjs-abj`, `main`,`channel1` | courante **`arena/e42869d7-epdtinjs-abj`** + 435 fichiers vs main | NON VÉRIFIABLE main remote ; décision §20 |
| C7 | **INJS_LMD** | `INJS_LMD_API_TOKEN` settings + doc `INJS_LMD_*`, `INJS_LMD...` | `injs_connector` **`api_token` lu pas injecté** ; `remote collection not yet automated` (`.env.exemple`) | CONFORME AVEC RÉSERVES |
| C8 | **`PRESENCES_QR`** | `PRESENCES_QR_WEBHOOK_*`, `PRESENCES_QR` mapping, `SyncOutboxEvent`, `notifier-pointage`, `AUDIT_PRESENCES_QR` | **Présences QR app non incluse dans SYGET** (backend `presences` voisin, `qr_badge_mobile`) ; notifier `LectureInteropConflit`, quarantaine... | CONFORME AVEC RÉSERVES |
| C9 | **OpenAPI** | `GET /api/openapi.yaml` ; `docs/openapi.yaml` ; `tests/test_openapi.py` | **17 chemins**, manuel, **pas génération auto**, `OpenAPISchemaView` `LoginRequiredMixin` | CONFORME AVEC RÉSERVES |
| C10 | **Reprise outbox** | `reprise/evenements`,`accuse`,`Outbox*`,`docs SPEC_REPRISE_OUTBOX_V1` | **`INTEROP_REPRISE_OUTBOX_ACTIVE` défaut off + `INTEROP_REPRISE_CONSOMMATEURS` vide + prototypes « ni authentification ni inscription » + `OutboxConsommateur.jeton_hash`** | CONFORME AVEC RÉSERVES |
| C11 | **GET INJS socle** | `get-injs-app/README` prompt Next.js/Drizzle | réalité **Django+React** `edts`+`/edt`, gi_* ; standalone `develop-get-injs-timetable-module` Next.js **non câblé** | NON CONFORME doc vs réel (GET INJS, voir AUDIT_GET_INJS_APP) |
| C12 | **`donnees-pretes`** (GET INJS) | audit racine `donnees-pretres` | code `campagnes/<pk>/donnees-pretes/` | contradiction (GET INJS) |
| C13 | **`@verifier_seance_modifiable`** | `verifier_seance_modifiable`, protection séances | audit antérieur : **recheck publication manquant** sur certains chemins `FormationModule*`/`_appliquer_formateur`/`reset`... | CONFORME AVEC RÉSERVES |
| C14 | **`Seance.duree_minutes`** | calculé + `PATCH` recalc | **pas `CHECK` DB**, `duree=0`, snapshot... | CONFORME AVEC RÉSERVES |
| C15 | **`auth_db`/`admin`** | `AUDIT-SYGET/07`,`10`,`11` P0 + lot1 `14` | `config.management.commands.auth_db`, **`admin`/`admin`**, `DJANGO_SUPERUSER_PASSWORD`, `seed_roles`, **non revérifié runtime** | NON VÉRIFIABLE + risque |
| C16 | **Secrets `.env.production` `.venv` `/livrables/`** | P0 `00`,`07`,`10`,`11`, lot1 `14` | `.gitignore`, `.dockerignore`, `COPY . .`, `/livrables/`, `LivrableDownloadView` | **NON CONFORME** |
| C17 | **TIME_ZONE** | `Europe/Paris` défaut | INJS **Abidjan** ; recommandé `Africa/Abidjan` ; `DJANGO_TIME_ZONE` ; séances heure murale | CONFORME AVEC RÉSERVES |
| C18 | **TEST PG vs SQLite** | dev/test SQLite `test.sqlite3`, `DJANGO_USE_SQLITE`, pytest SQLite | prod PG required ; `scripts/tests_postgres_jetable` PG16 ; `USE_TZ`... | CONFORME AVEC RÉSERVES |
| C19 | **`docs/` interne** | `docs/openapi.yaml`, `docs/syget_injs_lmd/*`, `docs/specification_metier` | **non revérifié ligne à ligne** | NON VÉRIFIABLE partiel |

**Contradiction générale :** `00` annonce « lecture seule + pas tests dynamiques » ; une **vérification `manage.py check`** a été ajoutée en Mission 1 **sans rien modifier**. `00` « honnêteté non vérifiable » reste valable ; seuls les **comptages** (C1/C2/C4) divergent avec **ce checkout**. 

---

## 17. Anomalies structurelles (en complément de l'audit antérieur `11_REGISTRE_ANOMALIES`)

Audit antérieur **exhaustif P0-P4** (`11`). Synthèse + ajouts vérifiés ce checkout :

**P0 :** secrets commités ; `auth_db admin/admin` ; `/livrables/` publics ; `.env.production` tracké ; `.venv` tracké ; `.dockerignore` insuffisant ; `COPY . .` ; image non épinglée ; `DJANGO_PRODUCTION` non forcé ; `DJANGO_SECRET_KEY` fallback `changeme-*` (hors prod) ; `postgres/postgres` ; `QR_SECRET` ; **2 IDOR** ; `affecter_ou_deplacer_auditeur` ; **no backup** ; `DJANGO_ALLOW_IFRAME`/`DJANGO_IFRAME_COOKIES` ; `SECURE_*` non exhaustifs ; `seed_roles` ; `auth_db` ; `cursor_agent_logger`. 
**P1 :** `salle_fixe_module` ; enseignant non simultané ; séance sans enseignant ; `formateur` sans vérif ; `best_effort`+non atomique+non reproductible+concurrence ; `FormationModule.volume_horaire` ; `formateur_*` effacé ; `planning_union` ; `FormationModule.date_*` ; `FormationModuleDelete` ; `FormationModule*`/`modifier_periode` après publication sans `verifier_seance_modifiable` ; `_appliquer_formateur_aux_seances` sans recheck ; `InscriptionService.inscrire` ; `MembreAddView` ; `reprogrammer_seance_annulee` sans route ; `SeanceAdmin` ; `AuditeurImportView` ; `RupAffectationFormateurView` ; `GroupeRegenererPlanningFormationView`. 
**P2 :** conflits non bloquants + `MAX_SEANCES_JOUR` + `HORS_PLAGE` + reliquat + `duree=0` + `not_before` + `apps/simulation` divergence + `FormationModule` doublon + `Inscription` doublon + `GroupeAuditeur` + `CASCADE`/`SET_NULL` silencieux + LMD non pilotant + `AnneeAcademiqueRef` + `Maquette VALIDEE` + `ECTS` + `CM/TD/TP` + `SalleProfilINJS`/`TypeLieu` + `FormateurProfilLMD` + `IndisponibiliteFormateur` + `CHEVAUCHEMENT_*` + `salle_id` + `formateur_nom` + `SeanceForm` vs `valider_patch` + `duree_minutes` non DB + **500**/`ProtectedError`/`IntegrityError` + `GET` écrit + suppressions silencieuses + `FormationModuleAddView` + `alert-error` + `form.errors` + `non_field_errors` + `SeancePreviewView` + `member` + `Livrables` + `SECRET_KEY` + `DEBUG` + `DJANGO_*` + CSP + SRI + CSV injection + `SimulationView` + `CASCADE`... 
**P3/P4 :** JS mort `horaires.js`/`wizard.js`, jQuery, `GeneratePlanning`,`FormateurRepository`,`_auto_renseigner`,`default_app_config`,`TypeFormationListView`,`export.html`,`module_form`,`overlaps`,`updateRemoveButtons`,`#selectAll`,`alert`,`table-responsive`,`aria`,`<button type>`,`CSRF`,**CP-SAT**, post-validation bloquante, `CHECK`,`ExclusionConstraint`,pagination,cache,`LoginRequiredMiddleware`,anti-bruteforce,`lockfile`,`pip-audit`,`/health`,backups,CM/TD/TP,`TypeLieu`,**RemovedInDjango60Warning**,N+1... 

**Non-vérifié runtime / non-opérationnel :** `@verifier_seance_modifiable` complet, PG concurrence, `openapi` validé, `NoReverseMatch`, `GET` écrit effectif, `form` dans `<tr>`, CDN, `requestSubmit`, `new Date`, `alert-error`, CSRF runtime, CVE, prod, `DJANGO_PRODUCTION`, `auth_db`, `INTEROP_*`,`PRESENCES_QR_*`,`INJS_LMD_*`,`DJANGO_*`,`STATIC_ROOT`,`backups`,`monitoring`,`navigateur`, `NoSuchElement`, `RemovedInDjango60Warning`. 

**Corrections appliquées lot1 (audit antérieur `14`, NON revérifié runtime en Mission 1) :** `verifier_seance_modifiable`, recheck publication, `ExternalEntityMapping`, `SeancePublicationRegistry`, `SyncOutboxEvent`, `scope`, `verrouiller_registre_session`, `_ControleCsrfInterop`, `hmac`, `profondeur_json`, `Outbox*`,`signals`,`CHECK`,`PROTECT`,`creer_compte_demo`,`auth_db`,... **non listés exhaustivement sans relire `14`.**

---

## 18. Réserves principales (CONFORME AVEC RÉSERVES) & NON CONFORME

**CONFORME (socle solide) :** architecture en couches ; Django 5.2.20 + Unfold ; 8 apps + `shared` ; **60 modèles + 104 migrations** ; cohérence ; ORM safe ; CSRF ; RBAC + scope ; `@transaction.atomic`+`select_for_update` ; **`SeancePublicationRegistry`+`SyncOutboxEvent`+`Outbox*`** ; `ExternalEntityMapping` ; `verifier_seance_modifiable` ; `_ControleCsrfInterop` ; `hmac` ; `SYGET_INTEROP_API_TOKEN` ; `PRESENCES_QR` HMAC ; prod flags conditionnels ; **124 tests + PG jetable + CI + `manage.py check` OK** ; `ruff`/`black`. `manage.py check` → **0 issues**. 

**CONFORME AVEC RÉSERVES :** menus ; workflows ; LMD ; `SeancePublicationRegistry` ; outbox ; simulation ; exports ; API ; prod flags ; **champs admin-only/non pilotants** ; `NON VÉRIFIABLE`. 
**NON CONFORME :** **P0 secrets + `auth_db` + `/livrables/` + `.env.production` + `.venv` + `.dockerignore` + IDOR + intégrité non-CHECK + enseignant non simultané + conflits non bloquants + moteur non garanti + chaîne publication incomplète + prod backups/`/health` + no-SSO (vs exigence mission SSO, Mission 3)**. 
**NON VÉRIFIABLE :** runtime/prod/PG/CVE/`DJANGO_PRODUCTION`/secrets runtime/`auth_db` runtime/`INTEROP_*`/`PRESENCES_QR_*`/`INJS_LMD_*`/`docs` interne/`makemigrations --check` rejoué/suite rejouée/`check --deploy`/Docker build/benchmarks/CDN/PG TLS/CVE/browser/`NoReverseMatch`. 

---

## 19. Points non vérifiables (NON VÉRIFIABLE)

Sans modifier ni exécuter en prod, **non confirmables** : 
- Suite pytest **complète rejouée** (chiffres = audit antérieur interne), `makemigrations --check`, `migrate` PG, `PRAGMA`/`CHECK`, `check --deploy`, Docker build, CVE/`pip-audit`. 
- **Runtime** : `DJANGO_PRODUCTION`, `DJANGO_SECRET_KEY`, `ALLOWED_HOSTS`, `CSRF_TRUSTED_ORIGINS`, `POSTGRES_*`/`DB_*`, `CONN_MAX_AGE`, `STATIC_ROOT`, `DJANGO_TIME_ZONE`, `DJANGO_TRUST_PROXY_SSL`, `DJANGO_ALLOW_IFRAME`, `DJANGO_IFRAME_COOKIES`, `DJANGO_LOG_LEVEL`, `PLANNING_LOG_LEVEL`, `EXPORT_LIBELLE_NIVEAU`, `DATA_UPLOAD_*`, `DJANGO_SQLITE_PATH`, `DEBUG`, `handler500`. 
- **Secrets runtime** : `SYGET_INTEROP_API_TOKEN`, `INJS_LMD_*`, `PRESENCES_QR_WEBHOOK_URL/SECRET`, `QR_SECRET`, `DJANGO_SUPERUSER_PASSWORD`, `auth_db`, `seed_roles`, `DATABASE_URL`, `postgres`. 
- **Interop runtime** : `INTEROP_REPRISE_OUTBOX_ACTIVE`, `INTEROP_REPRISE_CONSOMMATEURS`, `INTEROP_REPRISE_*`, `ConsommateurOutboxPrototype`, `PRESENCES_QR`, `INJS_LMD`, `Présences QR`, `backend-injs2026`, `verifier_isolement_interop` runtime, **`INJS_LMD_API_TOKEN` injection sortante**. 
- **Présences QR / Flutter / GET INJS voisins** : voir `AUDIT_GET_INJS_APP.md` ; Présences QR app non dans SYGET. 
- **`docs/` interne** non revérifié ligne à ligne ; `livrables_syget`, `Audit-SYGET`, `SYGET-INJS/dossier_trvx`, `.tmp`, `artifacts`, `logs`, `.coverage`, `test.sqlite3` non exécutés comme code. 
- **Production réelle, base prod, volumes Docker, branche `main` remote vs `arena`, `channel1`, commits non listés, INJS institutionnel externe.** 
- **Pas de benchmark mesuré** (100/1k/5k/10k/15k), N+1 mesuré, concurrence PG, **CSP, SRI, `X-Content-Type-Options`, `Referrer-Policy`, RLS, `RemovedInDjango60Warning` runtime, `NoReverseMatch`, `openapi` validé, `NoSuchElement`, `new Date`, CDN, `requestSubmit`, `alert-error`, `form` dans `<tr>`, `CSRF` runtime, `apps/simulation` runtime.**

---

## 20. Décisions institutionnelles manquantes

À **trancher par l'INJS / direction / sécurité** avant Mission 2+ (non inventées) :

1. **Référentiel maître** : INJS LMD reste **maître identités/inscriptions/étudiants/référentiels** ; SYGET **maître EDT/séances/contraintes/simulations/conflits/validations/publications** ; Présences QR **maître QR/pointages/retards/absences/justifications**. *(Objectif mission, à confirmer contractuellement.)* Mapping Mission 4 doc 8.
2. **Gestion des accès / SSO** : remplacer session Django par **OIDC** ? Quel IdP INJS ? Rôles, périmètres, désactivation, déconnexion, comptes de service, jetons interop, migration des comptes `auth_db`/`admin`, `RUP_EDT`, `Gestionnaire`... → **Mission 3 doc 7**. `NON VÉRIFIABLE` (aucun IdP vérifié).
3. **Branche/release** : `main` vs `channel1` vs `arena/*`, `epdtinjs-abj` vs `epdtcpfae`, **`backend-injs2026` vs `epdtinjs-abj` remote**, release SYGET à figer. 
4. **Données historiques GET INJS** : périmètre exact, format, clés (`cle_logique`,`seance_uuid`,`gi_*`), bases source, archivage lecture seule, **aucune suppression destructive**, mapping `ExternalEntityMapping`, historisation `SeanceHistorique`... → **Mission 5 doc 11**. 
5. **Présences QR** : contrat `SyncOutboxEvent`, `notifier-pointage`, `etudiants-attendus`, `InstantaneAttendusSeance`, `CLOTUREE`, HMAC, **qui consomme/acquitte**, `INTEROP_REPRISE_*`, `PRESENCES_QR_*`, `QR`, Flutter, géoloc, heartbeat... → **Mission 4 doc 10** + app voisine. 
6. **Sécurité/RGPD** : `auth_db`, secrets, `/livrables/`, PII `Auditeur`, `QR`, conservation, `CSP`, `SRI`, `RLS`, backup/PITR, `SECRET_KEY` rotation, `SameSite=None`, iframe. 
7. **Performance SLO** : N+1, cache, pagination, `gunicorn`, PG, `CONN_MAX_AGE`, CP-SAT vs greedy, reproductibilité, concurrence, `best_effort` vs strict, `max`, benchmarks. 
8. **Moteur EDT** : garanties dures (enseignant non simultané, salle, capacité, dispo, indispo, `CM/TD/TP`, `not_before`, `HORS_PLAGE`, `duree`, `not`...), `mode` strict vs best_effort, `planning_union`, `salle_fixe_module`, `mode_repartition`, reliquat, scénarios, `apps/simulation`, **`Maquette VALIDEE`, `ECTS`, `AnneeAcademiqueRef`, `FiliereRef`, `ParcoursRef`, `NiveauRef`, `SemestreRef`, `UE/ECUE`, `FamilleModuleRef`, `TypeGroupe`, `TypeLieu`, `CM/TD/TP`, `IndisponibiliteFormateur`, `Vague`, `Grade`, `JourFerie`, `Site/Batiment/Salle`, `FormationModule`, `Periode`, `Inscription`, `Groupe`, `Auditeur`, `Formateur`, `AffectationFormateurGroupe`, `ResponsableUnitePedagogique`, `ModuleTypeFormation*`, `PolitiqueContraintesSouples`...** non pilotants — `NON VÉRIFIABLE` institutionnel. 
9. **Remplacement GET INJS** : portée (garder GET INJS **archivé lecture seule** vs `Ne pas maintenir GET INJS comme second système opérationnel`), `emploi_du_temps` vs `SeancePublicationRegistry`, `gi_*`, `CampagneGeneration`, `ExecutionCampagne`, `ConflitCreneau`, `InscriptionImportee`, `DisponibiliteHoraire`, `CreneauTemplate`, `SeanceRegistre`, etc. → Mission 2/4/5. 
10. **`TIME_ZONE` `Europe/Paris` vs `Africa/Abidjan`, `DJANGO_TIME_ZONE`, séances heure murale, `USE_TZ`.** 
11. **Admin Unfold / `/livrables/`, `DJANGO_ALLOW_IFRAME`, `DJANGO_IFRAME_COOKIES`, `CSRF`, `X_FRAME_OPTIONS`.** 

*Aucune donnée institutionnelle n'a été inventée. Aucune contradiction n'a été masquée.*

---

## 21. Recommandations (non appliquées — Mission documentaire)

**Rappel interdiction :** rien n'a été modifié. Recommandations pour missions ultérieures / équipe :

1. **Sécurité P0** : sortir secrets (`.env.production`,`DJANGO_SECRET_KEY`,`POSTGRES_*`,`QR_SECRET`,`INTEROP`,`PRESENCES_QR`,`INJS_LMD`), **`auth_db` admin/admin off**, **`/livrables/` auth + hors static + PII**, **`.venv`/`.coverage`/`.tmp`/`logs`/`test.sqlite3` untrack**, `.dockerignore`, `COPY` ciblé, image épinglée, `DJANGO_PRODUCTION=1`, `check --deploy`, lockfile + `pip-audit`, **CSP/SRI**, rotation `SECRET_KEY`, `LoginRequiredMiddleware`, anti-bruteforce. `AUDIT-SYGET/12` lot1. 
2. **Intégrité** : `CHECK`, `ExclusionConstraint` anti-chevauchement, `duree=end-start`, `UNIQUE`, `on_delete`, `full_clean`, `reverse` migrations safe, `Seance.*`, `Registry`. 
3. **Moteur** : recheck `verifier_seance_modifiable`, enseignant non simultané, `salle_fixe_module`, `MAX_SEANCES_JOUR`, `HORS_PLAGE`, reliquat, `duree`, `not_before`, conflits bloquants, **reproductibilité**, **concurrence**, **post-validation bloquante**, atomicité, **(optionnel CP-SAT)**, scénario strict vs best_effort, `apps/simulation` aligner. 
4. **Publication/interop** : `notifier-pointage`, `CLOTUREE`, `quarantaine`, `etudiants-attendus`, `InstantaneAttendusSeance`, `reconcilier`, `empreinte`, `version`, `reprogrammer_seance_annulee`, **route**, `@verifier_seance_modifiable`, outbox durable, `acquitter`, `reprise`, **`INTEROP_REPRISE_*` activer après contrat**, HMAC, `jeton_hash`, `verifier_isolement_interop`, `INJS_LMD_API_TOKEN`. 
5. **Perf** : N+1, `select_related/prefetch`, cache, pagination, `CACHES`, `CONN_MAX_AGE`, `health`, `HEALTHCHECK`, **backup+PITR+restauration testée**, `migrate` prod contrôlée, `collectstatic`, `seed`, `cron`, benchmarks. 
6. **Frontend** : `alert-error`, `form.errors`, `non_field_errors`, `form` dans `<tr>`, `requestSubmit`, `TIME_ZONE`, JS mort, CDN+SRI, `aria`, `<button type>`, `table-responsive`, `FormationModuleAddView`, `SeancePreviewView`, `apps/simulation`, **`non-opérationnel backend`**. 
7. **Tests** : rejouer `pytest`, `ruff`,`black`,`check`,`check --deploy`, `makemigrations --check`, `migrate`, **PG jetable**, concurrence, `test_openapi`, `test_rbac_global`, `tests/injs_lmd`, no-op removal, `RemovedInDjango60Warning`, `test.sqlite3`, coverage. **Non modifier tests cassés sans justification.** 
8. **Remplacement GET INJS** : voir Mission 2-5 ; **SYGET non reconstruit, fonctionnalités préservées**, **GET INJS archivé lecture seule**, pas 2e système opérationnel, **additif, backup, non destructif**, SSO/OIDC, contrat API + OpenAPI, outbox, idempotence, révisions, accusés, rejeu. 

---

## 22. Registre de preuves (non exhaustif ; chemins sous `/Users/jckouassi/injslmd-112026/SYGET-INJS`)

**Projet :** `README.md`,`manage.py`,`pyproject.toml`,`requirements.txt`,`.env.exemple`,`.env.temps1.exemple`,`.env.production`,`.gitignore`,`.dockerignore`,`Dockerfile`,`docker-compose.yml`,`config/{settings,urls,views,api_views,livrables_views,apps,bootstrap_env,wsgi,asgi,admin,preview_middleware,cursor_agent_logger}.py`,`config/management/commands/{seed_roles,creer_compte_demo,auth_db,_resync_interop,resync_seances_formateurs,resync_seances_lieux}.py`,`config/apps.py`. 
**Apps :** `apps/{__init__,parametrage,referentiels,formations,auditeurs,groupes,seances,simulation,injs_lmd}` ; `apps/<app>/{apps,models,views,urls,admin,forms,services,repositories,conflicts,overlap,api_validation}.py`,`migrations/`,`templates/<app>/`. 
**Moteur :** `apps/seances/{services,conflicts,overlap,api_validation,repositories,forms,excel_export,pdf_export,docx_synthese}.py`,`apps/seances/planning/{orchestrator,constraints,occupations,repartition,room_allocator,trainer_allocator,locations,diagnostics}.py`,`apps/seances/templates/`,`apps/simulation/`. 
**Interop :** `apps/injs_lmd/{models,api_views,interop_urls,urls,scope,signals}.py`,`apps/injs_lmd/services/{sync_presences,injs_connector,importer,reprise_outbox,prototype_baux_outbox,prototype_receptions_outbox,vecteurs_reprise}.py`,`apps/injs_lmd/management/commands/*`,`apps/injs_lmd/templates/injs_lmd/`,`docs/openapi.yaml`,`docs/syget_injs_lmd/*`. 
**Shared :** `shared/{permissions,formations_scope,context_processors,admin,export_libelles}.py`,`shared/repositories/`,`shared/services/`,`shared/utils/json_limites.py`. 
**Templates :** `templates/base.html`,`templates/registration/login.html`,`templates/home/index.html`,`templates/livrables/index.html`,`templates/404.html`,`apps/*/templates/**`. 
**Tests :** `tests/` (124, `tests/conftest.py`,`tests/test_rbac_global.py`,`tests/test_openapi.py`,`tests/injs_lmd/*`,`tests/settings_postgres_jetable.py`),`scripts/tests_postgres_jetable.sh`,`scripts/tests_injs_isoles.py`,`scripts/install_ci_dependencies.sh`,`scripts/recette_*.sh`,`scripts/repeter_restauration_reprise*`. 
**CI/DevOps :** `.github/workflows/{CI,docker-main,docker-channel1,recette-docker}.yml`,`deploy/recette/*`,`.dockerignore`,`.gitignore`,`docker-compose.yml`,`docs/syget_injs_lmd/{DOSSIER_MISE_EN_SERVICE,GUIDE_SECURISATION_INTEROP,FICHE_PROTOCOL_LIVRAISON,SPECIFICATION_REPRISE_OUTBOX_V1,CONTRAT_RACCORDEMENT_SEANCES_INJS,AUDIT_ENVIRONNEMENTS_LECTURE_SEULE,ETAT_MATURITE_RACCORDEMENT_INJS,ARCHITECTURE_SYNCHRONISATION,ETAT_INTEROP_VERIFICATION,AUDIT_PRESENCES_QR}.md`. 
**Audit antérieur :** `SYGET-INJS/AUDIT-SYGET/00..14`, `Audit-SYGET/`, `SYGET-INJS/livrables_syget/`, `SYGET-INJS/dossier_trvx/`, `SYGET-INJS/docs/`. 
**Contrôles exécutés :** `manage.py check`→0 ; `apps.get_models()`→66/60 ; `find ... wc -l`→104 ; `git rev-parse/branch/remote/status/diff` ; `curl` GitHub 200 ; grep no-SSO. 

**Commandes exactes (lecture seule) :** `git -C .../SYGET-INJS rev-parse HEAD`, `git -C ... branch -a`, `git -C ... remote -v`, `git -C ... status --short`, `git -C ... diff --stat main...HEAD`, `.venv/bin/python --version`, `.venv/bin/python manage.py check`, `.venv/bin/python manage.py shell -c "from django.apps import apps; print(len(apps.get_models()))"`, `find apps -path '*/migrations/0*.py' | wc -l`, `curl -sS -m 15 -o /dev/null -w "%{http_code}" https://github.com/JCKOUASSI/backend-injs2026`, `curl ... https://api.github.com/repos/JCKOUASSI/backend-injs2026`. **Rien n'a été écrit.**

---

## 23. Synthèse pour la Mission 1

- SYGET-INJS = **Django 5.2.20 + Unfold**, **8 apps + shared**, **60 modèles + 104 migrations**, **server-rendered + HTMX + API JSON + admin**, **PG prod / SQLite dev**, **gunicorn**, **RBAC 4 rôles + scope**, **`SeancePublicationRegistry`+`SyncOutboxEvent`+`Outbox*`**, **OpenAPI 3.0.3 statique**, **124 tests + PG CI**, `manage.py check` **OK**. 
- **Fort socle pour remplacer GET INJS sans reconstruction**, **conserve menus/workflows/algorithmes**, **interop prête partiellement**. 
- **NON CONFORME production tel quel** (P0 sécurité, intégrité, moteur non garanti, chaîne publication incomplète, backups/`/health`, **pas SSO**). 
- **CONFORME AVEC RÉSERVES** fonctionnel/interop/perf/tests ; **NON VÉRIFIABLE** runtime/prod/PG/CVE/`docs`/institutionnel. 
- **Anomalies §16/§17/§18, contradictions §16, décisions §20, recommandations §21, preuves §22.** 
- **Mission 1 = examiner résultats antérieurs + vérifier sources + produire doc 1 + contrôle cohérence + anomalies + décisions + rapport** (§9 organisation mission). **Ne pas passer silencieusement à Mission 2 si bloquants :** bloquants non résolus listés §20 — **attendre bilan + arbitrage.**

*Fin AUDIT_COMPLET_SYGET.md — Mission 1 livrable 1.*
