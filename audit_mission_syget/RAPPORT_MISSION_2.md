# RAPPORT DE MISSION 2

**Mission 2 :** Documents **3 et 4** (`INVENTAIRE_EXHAUSTIF_MENUS_SYGET.md`, `MATRICE_REMPLACEMENT_GETINJS_PAR_SYGET.md`).
**Date :** 2026-12-03. **Mode :** lecture seule. **Aucune modification.** Aucun déploiement/commit. 

---

## 1. Examen des résultats précédents (étape 1)

- **Mission 1 revue** : `AUDIT_COMPLET_SYGET.md`, `AUDIT_GET_INJS_APP.md`, `RAPPORT_MISSION_1.md`. **Cohérence maintenue.** 
- **Audits antérieurs recoupés** : `SYGET-INJS/AUDIT-SYGET/06`,`11`,`12`,`13`, `Audit-SYGET`, **`livrables_syget/04_export_menus/menus_syget_injs.*`, `Audit-SYGET/export_menus_syget`**, **`MATRICE_REMPLACEMENT_GETINJS_PAR_SYGET.md` racine**, `AUDIT_GET_INJS_APP.md`, `AUDIT-SYGET`, `docs`, `Conception-GET-INJS`, `INTEGRATION-PRESENCES`, `frontend/src/menu/arborescence.js`, `frontend/src/menu/ecrans.js`. **Non recommencés.** 
- **Sources vérifiées** : `templates/base.html`,`home`,`livrables`,`registration`, `apps/*/templates`, `apps/*/urls.py`, `config/urls.py`, `apps/*/views.py`, `apps/*/admin.py`, `config/admin.py`, `shared/permissions.py`, `shared/formations_scope.py`, `apps/injs_lmd/scope.py`, `apps/injs_lmd/interop_urls.py`,`urls.py`, `config.management.commands.seed_roles`, **scan automatique `{% url %}`/`href`/`action`**, `apps.seances`,`apps.formations`,`apps.groupes`,`apps.auditeurs`,`apps.parametrage`,`apps.referentiels`,`apps.simulation`,`apps.injs_lmd`, **GET INJS `backend/edts` + `frontend`**, Présences QR `backend/presences`,`formations.QRToken`,`qr_badge_mobile`. 

## 2. Vérification des sources (étape 2)

- `manage.py check` déjà **0 issues** Mission 1. `grep`,`sed`,`cat`,`find`,`wc`. **Rien écrit.** 

## 3. Production des documents (étape 3)

Dossier `/Users/jckouassi/injslmd-112026/audit_mission_syget/`

| # | Livrable | Statut |
|---|---|---|
| 3 | `INVENTAIRE_EXHAUSTIF_MENUS_SYGET.md` | Produit |
| 4 | `MATRICE_REMPLACEMENT_GETINJS_PAR_SYGET.md` | Produit |
| Rapport | `RAPPORT_MISSION_2.md` | Produit |

Mission 1 docs 1-2 conservés. **00_INDEX initial.** Pas Mission 3+. 

## 4. Contrôle de cohérence (étape 4)

- **Inventaire menus (doc3)** ↔ **Matrice remplacement (doc4)** ↔ **Mission 1 docs**. 
- **Routes↔vues↔templates↔perm** cohérents (`apps/*/urls`,`views`,`templates`,`permission_required`,`seed_roles`,`PERM_*`,`admin`,`Unfold`). 
- **GET INJS** source (`edts`+`frontend`,`gi_*`,`C1-C10`,`Campagne`,`SeanceRegistre`,`Présences`,`formations.*`,`scolarite.*`) ↔ SYGET cible. 
- **GET `menu get_injs` → SYGET ; pas 2e système ; pas reconstruction ; pas simplification ; historique.** 

## 5. Preuves (étape 5)

doc3 §12 + doc4 §H + Mission1 §22/§16 + sources. `chemin`,`classe`,`fonction`,`modèle`,`route`,`test`,`commande`. **fait/hypothèse/recommandation.** `CONFORME*`,`NON CONFORME`,`NON VÉRIFIABLE`. 

## 6. Anomalies présentées (étape 6)

### 6.1 Inventaire menus (doc3)

- **`seances:audit_list` route+template+perm mais NON liée template.** `referentiels:type_list`,`simulation`,`injs_lmd`,`handler500`,`/livrables/`,`login links`,`Unfold`,`apps/simulation`,`CDN no SRI`,`alert`,`form`,`handler500`,`apps.simulation`,`admin`,`auth_db`,`P0`. 
- **Anomalies Mission1** `NON CONFORME`. 
- **Prior `menus_syget_injs.md` inexact** (labels `Auditeurs/Formateurs`,`Auditeurs`,`Formateurs`,`admin` `ConfigGroupe/JourCours/ScenarioSimulation/ModuleTypeFormationNiveau/CreneauTemplate`,`simulation` names,`groupes` names,`seances`,`...`) **corrigé**. 

### 6.2 Matrice remplacement (doc4)

**SYGET possède ce que prior `MATRICE...` disait absent** (React/`apps.simulation`/`canevas`/`Campagne`/versionnage/`gi`/interop/`OpenAPI`/`apps.injs_lmd`...) **corrigé**. 
**`CONFORME AVEC RÉSERVES`, `NON CONFORME`, `NON VÉRIFIABLE`.** 
**Sans équivalent SYGET** §F (GET `CreneauTemplate`,`CampagneGeneration`,`ExecutionCampagne`,`PolitiqueContraintesSouples`,`ConflitCreneau`,`DisponibiliteHoraire`,`InscriptionImportee`,`SeanceRegistre gi_*`,`SeanceHistorique`,`SeanceEvenement`,`SeanceInstantane`,`SalleGeo`,`peut_ouvrir`,`cle_metier`,`cle_occurrence`,`GENERATION/CANEVAS/MOTIF/P0/CHAINE/QR_V2/BASE/GENERATE...`,`v2/BENCH/GETINJS-V2/QR_V2`,`C1-C10 exact`,`formations.*`,`scolarite.*`,`QRToken`,`SessionModule`,`Affectation...`,`React GET`,`prototype`,...). 
**`NON CONFORME` SYGET** `P0`,`@verifier`,`conflits`,`moteur`,`reprogrammer`,`FormationModule`,`...`,`no SSO`,`no backup`,... (not perte feature ; anomalie). 

## 7. Décisions institutionnelles en attente (étape 7)

Ref Mission1 §20 + doc3 + doc4. **Non bloquant pour rédiger**, bloquant pour Mission 3+ : branche/release ; **SSO/OIDC**+rôles+mapping `IsEdt*/OPERATION_VIEW_ROLES/ADMIN_EDT/...` ; **maître référentiels + mapping doc8** ; **modèle canonique séance `AffectationCreneau`/`gi_*`/`SeancePublicationRegistry`/`Seance`/`formations.SessionModule`/`QRToken`** ; **événements `SeanceEvenement`/`SyncOutboxEvent`/Présences** ; **`CampagneGeneration` sans équivalent SYGET -> destination Mission3/4** ; **`C1-C10`,`PolitiqueContraintesSouples`,`canevas`,`Maquette`,`CM/TD/TP`,`VALIDEE`,`effectif`,`InscriptionImportee`,`Protected`,`MOTIF`,`force`,`QR_V2` non cible** ; **historiques GET `edts_*`,`gi_*`,`Seance*`,`Campagne`,`Conflit`,`Inscription`,`Dispo`,`...`,Présences** Mission5 ; **`CreneauTemplate`,`Conflit`,`Politique`,`...` migration/additif** ; **P0** ; **`TIME_ZONE`** ; **référentiels `DossierSystèmeLMDJOE`,`dossier_trvx`,`...`,`P0`,`CAHIER`,`Maquette`,`Référentiel*`,`TABLEAU-DECISION-34`,`Processus`,`PRÉSENCES`,`GET-INJS`,`INJS`,...**. 

**Ne pas passer silencieusement :** `NON CONFORME`/`NON VÉRIFIABLE` listés ; **Mission 3 attend validation**. 

## 8. Rapport de mission — statut

**Mission 2 terminée.** Conformité §9 étapes 1-8. **Aucune feature SYGET perdue. GET INJS remplacé mapping, historique préservé.** **Attendre validation avant Mission 3** (`ARCHITECTURE_INTEGRATION_SYGET_INJS_LMD`, `CONTRAT_API_SYGET_INJS_LMD`, `SPECIFICATION_SSO_SYGET_INJS`, `OpenAPI`,...). 

*Fin RAPPORT_MISSION_2.md.*
