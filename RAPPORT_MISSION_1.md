# RAPPORT DE MISSION 1

**Mission 1 :** Documents **1 et 2** (`AUDIT_COMPLET_SYGET.md`, `AUDIT_GET_INJS_APP.md`).
**Suite du projet :** Audit, architecture et préparation du remplacement de GET INJS APP par SYGET.
**Date :** 2026-12-03. **Mode :** lecture seule, **aucune modification**, aucun déploiement, aucun commit poussé, aucune suppression, aucune migration/base/config touchée.

---

## 1. Résultats précédents examinés (étape 1 mission)

Mission 1 est la première ; rien n'a été produit par cette mission auparavant. **Audits antérieurs externes examinés avant tout :**

- `SYGET-INJS/AUDIT-SYGET/00..14` (pack 15 docs, dont `00_SYNTHESE_EXECUTIVE`, `11_REGISTRE_ANOMALIES`, `12_PLAN_CORRECTIONS`, `13_ARCHITECTURE_CIBLE`, `14_CORRECTIONS_APPLIQUEES_LOT1`). **Non recommencé.** Recoupé.
- `Audit-SYGET/` racine mission (`SYGET-INJS-copie`, `SYGET-INJS-source`, `captures_modules_syget`, `documents_fonctionnement_syget`, `exemples_seances_exportees`, `export_menus_syget`).
- `SYGET-INJS/livrables_syget/`, `SYGET-INJS/dossier_trvx`, `SYGET-INJS/docs`, `SYGET-INJS/AUDIT-SYGET`.
- **GET INJS :** `AUDIT_GET_INJS_APP.md` racine, `MATRICE_REMPLACEMENT_GETINJS_PAR_SYGET.md` racine, `get-injs-app/`, `backend/edts/docs`, `dossier_trvx/GET-INJS*`, `dossier_trvx/Audit et Travaux de refonte du moteur de GET INJS APP.txt`, `dossier_trvx/develop-get-injs-timetable-module`, `livrables/GET-INJS-*`, `rapports/RAPPORT-*GETINJS*`, `backend/presences` + `docs/presences`, `get-injs-app/INTEGRATION-PRESENCES.md`.
- **Référentiels institutionnels examinés :** `DossierSystèmeLMDJOE/` (`CAHIER DES CHARGES FONCTIONNEL`, `Exigence P0`, `Formulation inverse`, `Système LMD ... A à Z`, `Démo`), `dossier_trvx/` (`INJS LMD`, `Référentiel*`, `Formations*`, `Organisation pedagogique`, `ADMINISTRATIF & SCOLARITE`, `Dossier documentaire officiel INJS`, `CANEVAS`, `Maquette`, `AUDIT-HUB-REFERENTIELS`, `INVENTAIRE-REFERENTIELS-MISSION-40`, `TABLEAU-DECISION-34-ELEMENTS`, `Manuel utilisateurs`, `PHASE*`, `Processus INJS`, `Processus académique`, `Présences QR`, `GET-INJS`, `backend-injs2026`...), `ANNEXE-MAQUETTES-INJS.md`, `Conception-GET-INJS.txt`, `README.md`, `INJS` refs, `backend/referentiel_injs`, `backend/referentiels`, `backend/scolarite`, SYGET `apps/referentiels`, `apps/injs_lmd`, `apps/parametrage`, `livrables_syget/04_export_menus`. **Aucune donnée institutionnelle inventée.** Détail Mission 4 (doc 8).

---

## 2. Vérification des sources (étape 2)

### 2.1 Première action : accessibilité réelle

- **Sources locales accessibles.** `/Users/jckouassi/injslmd-112026/{SYGET-INJS,Audit-SYGET,DossierSystèmeLMDJOE,dossier_trvx,get-injs-app,backend,frontend,qr_badge_mobile,livrables,rapports,docs,...}`. Chemins réels confirmés (`ls`,`find`). **Note :** accents `DossierSystèmeLMDJOE`, `SYGET-INJS/dossier_trvx`. 
- **`DossierSystèmeLMDJOE`** contient `.txt`/`.docx`/`.pdf` + `Démo`. **`dossier_trvx`** doc + sources (`develop-get-injs-timetable-module`,`qr-presence-tracking-system`). **`Audit-SYGET`** doc + copies. **`SYGET-INJS`** est **dépôt Git autonome** ; **backend/edts n'est pas un repo** ; **racine non Git**. 
- **GitHub :** `https://github.com/JCKOUASSI/backend-injs2026` **HTTP 200** + API 200 (pas 403). `SYGET-INJS` remote `JCKOUASSI/epdtinjs-abj`. **Aucune affirmation sur contenu distant au-delà** ; analyse sur copie locale. **Rien poussé.** 

### 2.2 Chemins réels (1re règle)

| Projet | Chemin réel | Git | Remote |
|---|---|---|---|
| **SYGET** | `/Users/jckouassi/injslmd-112026/SYGET-INJS` (+`config`,`apps`,`shared`,`templates`,`tests`,`docs`,`AUDIT-SYGET`,`livrables_syget`,`dossier_trvx`,`.venv`,`test.sqlite3`) | **oui** | `JCKOUASSI/epdtinjs-abj` |
| **INJS LMD** | `/Users/jckouassi/injslmd-112026/backend` + `/frontend` | non (racine non git) | `JCKOUASSI/backend-injs2026` |
| **GET INJS** | `backend/edts` + `frontend/src/pages/getinjs` + `/edt` + `/get-injs-app` + `get-injs-app/` docs + `dossier_trvx/develop-get-injs-timetable-module` (prototype non câblé) | non repo | — |
| **Présences QR** | `backend/presences` + `qr_badge_mobile` Flutter + `formations.QRToken` | non repo | — |
| **Référentiels** | `DossierSystèmeLMDJOE`, `dossier_trvx`, `Audit-SYGET`, `backend/scolarite`,`formations`,`referentiels`,`referentiel_injs`, `SYGET apps/referentiels`,`apps/injs_lmd`, `apps/parametrage` | docs + app | — |

### 2.3 Branches & commits (2e règle)

- **SYGET :** HEAD `6e6508761c572bf0b8f9a7ec64de496467becf88`, branche **`arena/e42869d7-epdtinjs-abj`** (+`main`,`origin/main`,`origin/arena/...`,`origin/HEAD`), **`main...HEAD` +435/-911/71293**, arbre **non propre**, `.venv`+`.coverage` trackés. CI `main`+`channel1`. **Décision §5.**
- **INJS LMD `edts` :** **non repo ; branche/commit NON VÉRIFIABLE.** Django **5.1.4**+DRF 3.15.2. **GET INJS ≠ SYGET.** 
- **Rien modifié par cet audit.** 

### 2.4 Contrôles lecture seule exécutés réellement

- **SYGET `manage.py check` → `System check identified no issues (0 silenced).`**
- **`apps.get_models()` → 66 objets ; 60 applicatifs + 6 builtins.**
- **Comptages :** 8 apps ; **104 migrations SYGET** ; 124 tests SYGET ; **GET INJS 18 modèles + 13 migrations + 70 routes + 34 tests/573 `def test`** ; 4 rôles SYGET ; 17 OpenAPI SYGET ; `gi_*`. 
- `git rev-parse`,`branch`,`remote`,`status`,`diff --stat main...HEAD`, `curl` GitHub `200`, `find`,`grep`,`wc`,`sed`,`cat`. **Aucune écriture.** 
- **Suite pytest non rejouée** (interdiction + arbre sale) ; chiffres = audit antérieur interne ; **`NON VÉRIFIABLE`.** 

---

## 3. Documents produits (étape 3)

Dossier : `/Users/jckouassi/injslmd-112026/audit_mission_syget/`

| # | Livrable | Statut |
|---|---|---|
| **1** | `AUDIT_COMPLET_SYGET.md` | **Produit** |
| **2** | `AUDIT_GET_INJS_APP.md` | **Produit** |
| **Rapport** | `RAPPORT_MISSION_1.md` | **Produit** |

Ce n'est **que** la Mission 1 ; **`00_INDEX.md` + docs 3-12 = missions suivantes**, non produits ici. 

---

## 4. Contrôle de cohérence (étape 4)

- **Terminologie unifiée** entre doc1/doc2 : SYGET `Seance`/`SeancePublicationRegistry` vs GET INJS `EmploiDuTemps`/`AffectationCreneau`/`SeanceRegistre`/`gi_*` ; `SyncOutboxEvent` **SYGET uniquement** vs `SeanceEvenement`/`gi_seance_evenement` GET + Présences QR partagée ; **Présences QR maître** ; **INJS LMD maître** ; **SYGET unique EDT cible**. 
- **Précisions vérifiées et intégrées** (recoupement sous-agent + sources) : GET INJS **18 modèles + 13 migrations + 70 routes** ; `scolarite.Groupe`,`formations.RefFormation`,`formations.RefSalle`,`formations.Formateur`,`formations.QRToken`,`scolarite.AnneeAcademique`,`scolarite.AffectationPedagogique`,`scolarite.AffectationGroupe`,`formations.SessionModule` ; `AffectationCreneau.nature`, `enseignant_id` entier + `formateur` fallback ; `population_type` polymorphique ; `gi_*` ; `PolitiqueContraintesSouples.actives=False` ; **C1→C10 + souples** ; **canevas officiel 24** ; `peut_ouvrir_session_presence` v2 `False` ; **no webhook/no `SyncOutbox` dans `backend`, `SeanceEvenement`+pull**. 
- **Statuts** `CONFORME/CONFORME AVEC RÉSERVES/NON CONFORME/NON VÉRIFIABLE` appliqués ; `CONFORME AVEC RÉSERVES` vs `NON CONFORME` vs `NON VÉRIFIABLE` non confondus. 
- **Aucune fonctionnalité SYGET perdue** : doc1 inventorie ; remplacement = Mission 2 ; **SYGET non reconstruit, non simplifié** ; **GET INJS pas 2e système** ; **historique préservé**. 
- **Corrections appliquées** au doc2 après contradiction vérifiée (`scolarite.*`,`formations.*`,`actives`,`gi_seance_evenement`,`QRToken`, v2). 

---

## 5. Anomalies présentées (étape 6)

**SYGET (doc1 §16/§17/§18) :** P0 sécurité secrets/`auth_db admin`/`/livrables/`/`.env.production`/`.venv`/`.dockerignore`/`COPY`/IDOR/PG-TLS/no backup ; P1 `salle_fixe_module`,enseignant,`FormationModule`,publication,`reprogrammer...`,`RUP`,`Membre`,`SeanceAdmin`,`AuditeurImport`,`FormationModuleAddView`,`SeancePreview`,... ; P2 conflits non bloquants,`CASCADE`,LMD non pilotant,`apps/simulation`,... ; intégrité no `CHECK`/`ExclusionConstraint` ; moteur non garanti/atomique/reproductible/concurrent ; no SSO ; no `/health` ; no cache/pagination ; no CVE ; **fonctionnalités UI non opérationnelles backend** ; **anomalies menus**. 
**GET INJS (doc2 §13) :** **G1-G17 contradictions** ; pas SSO ; `PROTECT/CASCADE`,`ProtectedError`,`SET_NULL`,`population polymorphe`,`enseignant_id`,`formations.SessionModule`,`gi_*` vs `AffectationCreneau`,`peut_ouvrir...` v2,`TERMINE_AVEC_ANOMALIES`,`donnees-pretes`,`PolitiqueContraintesSouples`,`actives`, `Politique`... ; **no webhook/no SyncOutbox backend** ; **prototype C non câblé** ; **`get-injs-app` docs-only** ; **Présences QR source séance** ; **QR-v2 non badgeables** ; docs NON CONFORME + NON VÉRIFIABLE. 
**Aucune anomalie masquée.** 

---

## 6. Décisions institutionnelles en attente (étape 7)

Référence complète `AUDIT_COMPLET_SYGET.md` §20 + `AUDIT_GET_INJS_APP.md`. **Décisions bloquantes pour poursuivre (ne pas deviner) :**

1. **Branche/release SYGET** `arena/*` vs `main` vs `channel1`, `epdtinjs-abj` vs `epdtcpfae`, `backend-injs2026`. 
2. **SSO/OIDC** `SYGET-INJS`+`backend`+Présences QR+Flutter, IdP, rôles, `RUP_EDT`,`ADMIN_EDT`,`DIRECTION_EDT`,`GESTIONNAIRE_EDT`,`PLANIFICATION_ROLES`,`VALIDATION_ROLES`,`OPERATION_VIEW_ROLES`, comptes `auth_db`, désactivation, déconnexion, services `SYGET_INTEROP_API_TOKEN`,`INJS_LMD_*`,`PRESENCES_QR_*`. (Mission 3.) 
3. **Maîtrise référentiels** : INJS LMD maître ; SYGET maître EDT ; Présences QR maître présence ; `AffectationCreneau` vs `gi_*` vs `SeancePublicationRegistry` vs `formations.SessionModule` vs `scolarite.*` cible. (Mission 3/4.) 
4. **Modèle canonique séance Présences QR** `AffectationCreneau`+base partagée vs `gi_seance_registre` API vs SYGET `SeancePublicationRegistry`+`SyncOutboxEvent` ; `peut_ouvrir...` ; v2 non badgeables. (Mission 4 doc 10.) 
5. **Événements** GET `gi_seance_evenement` pull vs SYGET `SyncOutboxEvent` push HMAC + outbox inerte vs Présences QR ; `SyncOutboxEvent`... ; `acquitter`,`reprise`. (Mission 3 doc 6 + Mission 4 doc 9.) 
6. **Historiques GET INJS préservés** périmètre `edts_*`,`gi_*`,`SeanceRegistre`,`SeanceHistorique`,`SeanceEvenement`,`SeanceInstantaneAttendus`,`CampagneGeneration`,`ExecutionCampagne`,`ConflitCreneau`,`InscriptionImportee`,`DisponibiliteHoraire`,`CreneauTemplate`,`Politique...`,`Revision`,`Periode`,`ExecutionLigne`,`VerrouJour`,`SalleGeolocalisation`, Présences `Pointage`,`QRToken`,`AuditLog`,`EncadrantSeance`,`SessionModule`,`Rattrapage`,`NotificationAbsence`,`DeviceBinding` ; mapping SYGET `ExternalEntityMapping`,`SeancePublicationRegistry`,`SyncOutboxEvent`,`Planning*` ; backup/restauration ; non destructif ; read-only. (Mission 5.) 
7. **Sécurité P0** secrets,`auth_db`,`/livrables/`,`.venv`,`.env.production`,`.dockerignore`,PG,backups,`SECRET_KEY`,`CSP/SRI`,PII,`QR`,`RLS`. 
8. **Moteur EDT** garanties dures, CP-SAT vs greedy/backtracking, `C1-C10`, souples `actives`, `best_effort`,`reproductible`,`concurrence`,`Politique`,`Maquette`,`CM/TD/TP`,`Indisponibilite`,`canevas`, `VALIDEE`,`force`,`version`,`MOTIF`,... (SYGET conservé, pas simplifié.) 
9. **`TIME_ZONE` `Europe/Paris` vs `Africa/Abidjan`.** 
10. **`DossierSystèmeLMDJOE`,`dossier_trvx`,`Audit-SYGET`,`livrables`,`rapports`,`Dossier documentaire officiel INJS`, `Référentiel*`,`Maquette`,`P0`,`TABLEAU-DECISION-34`,`CAHIER`,`Processus`,`Présences`,`GET-INJS`,`SYGET-INJS/AUDIT-SYGET`,`GRADES`,`Formations`,`ADMINISTRATIF`,`LMD A-Z`** quels documents font foi (contradictions non masquées ; `NON VÉRIFIABLE`). 

**Conclusion mission :** **pas de blocage technique empêchant de rédiger les docs**, mais **décisions institutionnelles §5 + contradictions + NON VÉRIFIABLE** doivent être arbitrées avant **Mission 2+** ; **ne pas passer silencieusement**. 

---

## 7. Preuves (étape 5)

Voir `AUDIT_COMPLET_SYGET.md` §22 + `AUDIT_GET_INJS_APP.md` §16 + §3. **`chemin`,classe,fonction,modèle,route,contrainte,test,commande`.** `manage.py check`, `apps.get_models()`, `find wc`, `git`, `curl`, sources. **Distinction fait/hypothèse/recommandation.** **Rien inventé.** 

---

## 8. Bilan de la Mission 1 (à présenter avant poursuite)

### 8.1 Faits vérifiés

- SYGET-INJS = **Django 5.2.20+Unfold, 8 apps+shared, 60 modèles+104 migrations, server-rendered+HTMX+API JSON+admin, PG prod/SQLite dev, gunicorn, RBAC 4 rôles+scope, `SeancePublicationRegistry`+`SyncOutboxEvent`+`Outbox*`, OpenAPI 3.0.3 statique, 124 tests+PG CI, `manage.py check` OK**. `Python 3.15.2 venv / cible 3.12`. 
- **`manage.py check` → 0 issues ; 66/60 modèles ; 104 migrations.** 
- GET INJS = **`backend/edts` Django `edts` (Django 5.1.4+DRF 3.15.2 INJS LMD), React `/get-injs-app`,`/edt*`, `/api/edts/*`+`/api/timetable/*`, 18 modèles+13 migrations+`gi_*`, 70 routes, moteur `moteur/` C1-C10+souples+backtracking+`Politique`, campagnes, publication atomique, interop `/api/edts/interop/*`, `SeanceEvenement`, pull ; Présences QR `AffectationCreneau`+`formations.QRToken`+`backend/presences`+Flutter `qr_badge_mobile`, no webhook/no SyncOutbox backend ; `SyncOutboxEvent` only SYGET-INJS**. `get-injs-app` docs-only ; **`dossier_trvx/develop-get-injs-timetable-module` Next.js/Drizzle prototype non câblé archivé**. 
- **GET INJS remplacé par SYGET unique ; Présences QR demeure ; INJS LMD maître ; SYGET maître EDT ; API sécurisées cible ; pas 2e système ; historique préservé ; SYGET non reconstruit/simplifié.** 
- **Prior audits + référentiels examinés ; contradictions listées ; rien inventé.** 

### 8.2 CONFORME

`manage.py check`, socle Django, ORM, RBAC, `@transaction.atomic`, publication SYGET, `gi_*`, `CreneauTemplate`, C1-C10, `EmploiDuTemps`, `SeanceRegistre`, Présences QR chaîne `AffectationCreneau`, `SeanceEvenement`, etc. 

### 8.3 CONFORME AVEC RÉSERVES

menus/workflows/LMD/API/interop/simulation/exports ; `SYGET...`, `GET INJS...` ; `Politique`,`gi`,`Présences`,`v2`,`Campagnes`,`historique` ; docs `CONFORME AVEC RÉSERVES`. 

### 8.4 NON CONFORME

SYGET **P0 sécurité + intégrité + moteur non garanti + chaîne publication + prod backups + no-SSO**. GET INJS **doc socle Next.js/Drizzle + contradictions G1-G17 + Présences QR source + no webhook backend + `actives` + `donnees-pretes` + `TERMINE...`**. 

### 8.5 NON VÉRIFIABLE

runtime/prod/PG/CVE/`docs` interne/`docs get` + `gi_*` réels + `AffectationCreneau` pointages + Présences QR prod + Flutter + `OPERATION_VIEW_ROLES` + `QR` + branche `edts` + `edts` repo + `auth_db` + `SYGET` replay + `makemigrations` + `check--deploy` + Docker + benchmarks + `migration reverse` + `docs/` + `DossierSystèmeLMDJOE`/`dossier_trvx` faits institutionnels vs code + contradictions §16/§12. 

---

## 9. Rapport de mission — statut

**Mission 1 terminée.** Deux documents produits + ce rapport. **Aucune modif.** **Conformité mission §9 étapes 1-8.** **Attendre validation avant Mission 2** (`INVENTAIRE_EXHAUSTIF_MENUS_SYGET`, `MATRICE_REMPLACEMENT`, `00_INDEX`, etc.). **Ne pas passer silencieusement.** 

*Fin RAPPORT_MISSION_1.md.*
