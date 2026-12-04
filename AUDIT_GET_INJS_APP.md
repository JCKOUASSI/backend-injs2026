# AUDIT GET INJS APP (module EDT existant à remplacer)

**Mission :** Audit, architecture et préparation du remplacement de GET INJS APP par SYGET — **Mission 1, Livrable 2**.
**Objet :** GET INJS APP = **ancien module de gestion des emplois du temps** à remplacer par **SYGET** ; **Présences QR demeure** module institutionnel de présences. 
**Date :** 2026-12-03 (lecture seule). **Aucune modification.**
**Cible :** `Ne pas reconstruire SYGET`, `Ne pas simplifier`, `Faire de SYGET le système unique`, `Préserver toutes les données historiques GET INJS`, `Ne pas maintenir GET INJS comme second système opérationnel`. Ce document **identifie ce qui doit être remplacé, conservé (comme référence/migration) ou archivé**, et **cartographie les dépendances Présences QR**.

---

## 0. Méthodologie & honnêteté (identique à `AUDIT_COMPLET_SYGET.md` §0)

Lecture seule ; aucune modif code/migration/base/config/prod ; aucun déploiement ; aucune suppression ; aucun Git modifié ; aucun commit poussé. **Preuves** `chemin:ligne`, classe, fonction, modèle, route, contrainte, test. Statuts **CONFORME / CONFORME AVEC RÉSERVES / NON CONFORME / NON VÉRIFIABLE**. *Fait vérifié* ≠ *hypothèse* ≠ *recommandation*. **Audits antérieurs examinés avant tout (§3), non recommencés.** Aucune donnée/feature/endpoint/règle institutionnelle inventée.

---

## 1. Chemins réels (GET INJS APP) — **contradiction résolue**

**Il n'existe pas d'application GET INJS distincte dans ce dépôt.** Trois artefacts à distinguer :

| # | Chemin réel | Nature vérifiée |
|---|---|---|
| **A** | `/Users/jckouassi/injslmd-112026/backend/edts` | **GET INJS opérationnel** : app Django `edts` dans le projet **INJS LMD** (`backend`, **Django 5.1.4 + DRF 3.15.2**, `backend/config`, `settings.AUTH_USER_MODEL`, base INJS LMD). API `/api/edts/` + alias `/api/timetable/`. **C'est ce qui tourne.** |
| **B** | `/Users/jckouassi/injslmd-112026/get-injs-app` | **Docs + contrat uniquement** : `README.md`, `Conception-GET-INJS.txt`, `PROMPT-MAITRE-GET-INJS.txt`, `INTEGRATION-PRESENCES.md`, `data/referentiel.json`. **Pas de code.** README renvoie au socle réel `backend/edts` + React `/edt`. |
| **C** | `/Users/jckouassi/injslmd-112026/dossier_trvx/develop-get-injs-timetable-module` | **Prototype Next.js 16.2.6 + Drizzle ORM + React 19 + PostgreSQL standalone** (`package.json`, `src`, `drizzle.config.json`, `get-injs-app` nested). **Capture documentaire dans `dossier_trvx`, NON câblée** au backend INJS LMD, **non opérationnel**, **pas un 2e système** à maintenir. |
**Frontend GET INJS (opérationnel) :** `/Users/jckouassi/injslmd-112026/frontend` (React) `src/pages/getinjs/*`, routes `App.jsx` `/get-injs-app`, `/edt*`. 
**Présences QR :** app Django `/Users/jckouassi/injslmd-112026/backend/presences` + **Flutter** `/Users/jckouassi/injslmd-112026/qr_badge_mobile` (+ `dossier_trvx/qr-presence-tracking-system`, `dossier_trvx/Manuel_jeu_PrésencesQR2026`). **Présences QR reste maître QR/pointage/retards/absences/justifications.**
**Contradiction NON CONFORME documentaire :** `get-injs-app/README.md` et certains prompts (`PROMPT-MAITRE-GET-INJS`, `dossier_trvx/GET-INJS...`, `Conception-GET-INJS`) décrivent un socle **Next.js/Drizzle** ; **la réalité vérifiée = Django + DRF + React** (`edts`, `/edt`). Le README le reconnaît explicitement (« socle réel ... Django (API REST) + React ... adaptation documentée ») mais le **prompt maître initial** contredit le code. Voir §12.
**Git :** `backend/edts` **n'est pas un dépôt Git séparé** ; `backend` n'est pas un repo ; **racine `/Users/jckouassi/injslmd-112026` non Git**. Dépôt principal distant `JCKOUASSI/backend-injs2026` (HTTP 200 vérifié). **Branche/commit précis de `edts` NON VÉRIFIABLE** (pas de `.git` local sous `backend`). Le prototype C a son propre `node_modules` éventuel, **non examiné comme code applicatif**. 

---

## 2. Architecture globale GET INJS

| Couche | Technologie | Emplacement |
|---|---|---|
| API REST | **Django REST Framework** `3.15.2`, Django `5.1.4`, React socle `backend-injs2026` | `backend/edts/*`, `backend/config` |
| Auth | `settings.AUTH_USER_MODEL`, `rest_framework`, `authentication.permissions._has_role`, `IsEdt*`, `IsAuthenticated`, **pas SSO** dédié GET INJS | `backend/edts/permissions.py`, `backend/authentication` |
| Moteur pur | **Python pur déterministe** `edts/moteur/` | `backend/edts/moteur/*` |
| Données | Django ORM ; **base INJS LMD partagée** avec Présences QR `presences` ; `scolarite`, `formations`, `groupes`, `referentiels`, `ressources_humaines` ; tables `gi_*` ; `AnneeAcademique`... | `backend/edts/models*.py`, `backend/scolarite`, `backend/formations`, `backend/presences`, `backend/groupes`... |
| Frontend | React `frontend/src/pages/getinjs/*`, `/edt`, `/get-injs-app`, rôles `OPERATION_VIEW_ROLES`, `ProtectedRoute`, `Layout`, **`EDT` UI** | `frontend/src/App.jsx`, `frontend/src/pages/getinjs/` |
| Docs | `get-injs-app/`, `backend/edts/docs/Conception-GET-INJS.txt`, `dossier_trvx/...`, `livrables/GET-INJS-*`, `rapports/RAPPORT-*GETINJS*`, `Conception-GET-INJS.txt` | — |
| Moteur | `edts/moteur/{annee,besoins,besoins_maquette,calendrier_*,campagnes,campagnes_v2,canevas_officiel,constitution,contraintes,dimensionnement,generation,identifiants,import_inscrits,interop_presences,occupation_v2,orchestration,planification_v2,publication,qr_v2,validation,...}` + v2 `application_v2`,`planification_v2`,`occupation_v2`,`qr_v2` | `backend/edts/moteur/` |
| Tests | `backend/edts/tests/` (incl `test_interop_presences`, `test_campagnes`, ...) | `backend/edts/tests/` |

**URL mounting `backend/config/urls.py` :** `path('api/edts/', include('edts.urls'))`, `path('api/timetable/', include('edts.urls'))` (**alias**, no namespace dup), `GET /api/health/`, `GET /api/edts/lmd/conception/`, `/api/docs/`. `edts.urls` `app_name` absent. (`backend/edts/urls.py`,`backend/config/urls.py`.)
**Statut :** **CONFORME AVEC RÉSERVES** (app opérationnelle + interop ; voir anomalies §13). GET INJS lui-même **n'est pas reconstruit** ; en cible il **n'est pas 2e système** mais **remplacé par SYGET**, **archivé**.

---

## 3. Audits antérieurs examinés (non recommencés)

- **Racine mission `AUDIT_GET_INJS_APP.md`** (existant, 16 Ko, examiné) : architecture, `get-injs-app/` docs-only, `CampagneGeneration`/`ExecutionCampagne`, API `/campagnes/`, cycle, concurrence... **Contradiction vérifiée C12** : il cite `POST /campagnes/<pk>/donnees-pretres/`, **code réel `donnees-pretes/`**. Il cite `TERMINE_AVEC_ANOMALIES` relance, **code `TERMINE_AVEC_ANOMALIES→EN_COURS` seulement, jamais `VALIDE`**. Il ne mentionne pas l'app standalone C ni le fait que Présences QR lit `AffectationCreneau` et non `gi_*`. 
- **`get-injs-app/README.md` + `INTEGRATION-PRESENCES.md`** (contrat Présences, `gi_*`, `peut_ouvrir_session_presence`, `PUBLIEE/MODIFIEE`, `ProtectedError`, `presences.Pointage.seance_edt`, `formations.RefSalle`, `scolarite.AffectationPedagogique`, **14 tests `test_interop_presences.py`**, **alias `/api/timetable/interop/`**, cycle `BROUILLON→SIMULATION→...→TERMINEE`, matrice permissions, `salle geolocalisation`...). **CONFORME AVEC RÉSERVES.**
- **`backend/edts/docs/Conception-GET-INJS.txt` + `get-injs-app/Conception-GET-INJS.txt` + `docs/getinjs/`** (processus + commandes, route `donnees-pretes`, servie `GET /api/edts/lmd/conception/`, `livrables` `GET-INJS...`). 
- **`dossier_trvx/`** : `Audit et Travaux de refonte du moteur de GET INJS APP.txt`, `GET-INJS — PROMPT MAÎTRE FINAL.txt`, `PHASE 2/13`, `Refonte EDT-INJS-LMD`, `MATRICE TECHNIQUE DES INDICATEURS DU TABLEAU DE BORD EDT`, `Processus expert A→Z`, `develop-get-injs-timetable-module`, `qr-presence-tracking-system`, `Manuel_jeu_GETINJSAPP2026`, `Manuel_jeu_PrésencesQR2026`, `Audit-SYGET`, `livrables`... **examinés, non recommencés.**
- **`livrables/GET-INJS-*`** : `ALGORITHME-ACTUEL`, `DIAGNOSTIC-QR`, `REFONTE PHASE 0-6`, `SYNCHRONISATION-QR-ETAT-TECHNIQUE`, `SUITE-AUDIT-CHEMINS`, `QUALIFICATION-POSTGRESQL`, `RECETTE`, `POSTGRESQL-ISOLE`, `SOURCES`, `SCHEMA`, `PROCEDURE-GET-INJS-3500`, `RAPPORT-RAPPROCHEMENT-VOLUMES`, `COMMANDES-AUDIT-VOLUMES`, `PHASE-7`, patches `getinjs-*`. **examinés.**
- **`rapports/RAPPORT-FINAL-GETINJS.md`, `RAPPORT-MOTEUR-GETINJS2026.md`, `RAPPORT-MISSION-41-UE-ECUE`, `RAPPORT-CONFIGURATION-REFERENTIEL-INJS`, `RAPPORT-CONTROLE-323-UE`, `RAPPORT-EXECUTION-TESTS`, `RAPPORT-VALIDATION-FINALE`.** 
- **`backend/AUDIT*` éventuels + `docs/getinjs`.** **`backend/edts/tests`.** 
**Aucun de ces résultats n'est réécrit ; les contradictions sont listées §12.**

---

## 4. Application Django `edts`

**App `backend/edts`** (`apps.py` `name='edts'`, `verbose_name='LMD – Emploi du temps'`, **app_label `edts`**). `__init__` vide. **`admin.py`** `@admin.register(EmploiDuTemps,AffectationCreneau,ConflitCreneau,InscriptionImportee,PolitiqueContraintesSouples)`. `permissions.py`. `services.py`. `urls.py`. **Pas `models_*.py` en plus ? `models.py` + `models_fondations.py` + `models_interop.py`.** 13 migrations `0001..0013`. 
**Références scolaritaires réelles (GET INJS ne duplique pas les référentiels, cf `get-injs-app/README`) :** `scolarite.AnneeAcademique`, `scolarite.ECUE`, `scolarite.AffectationPedagogique`, `formations.*` (`Formation`, `Groupe`, `Formateur`, `RefSalle`, `Participant`, `QRToken`, `SessionModule`, `Formateur`...), `formations.RefSalle`, `settings.AUTH_USER_MODEL`. **Référentiel source = INJS LMD.** (`backend/edts/models*.py`, `backend/presences/seances_edt_services.py`.)

---

## 5. Modèles GET INJS (18 ; `models.py` 9 + `models_fondations.py` 4 + `models_interop.py` 5)

### 5.1 `backend/edts/models.py`

**`POPULATION_TYPE_CHOICES`** `FORMATION/GROUPE/ENSEIGNANT/SALLE`. **`EDT_STATUT_CHOICES`** `BROUILLON/EN_VALIDATION/VALIDE/PUBLIE/ARCHIVE`. **`CONFLIT_TYPE_CHOICES`** `HORAIRE_ENSEIGNANT/HORAIRE_GROUPETUDIANT/HORAIRE_SALLE/HORAIRE_MODULE/CAPACITE/COMPATIBILITE_SALLE/HORS_CALENDRIER/DISPONIBILITE/MANUEL`. **`DISPONIBILITE_STATUT_CHOICES`** `DISPONIBLE/INDISPONIBLE/PREFERENCE`. **`JOUR_CHOICES`.** `JOUR`... 

| Modèle | Champs clés | Relations / contraintes |
|---|---|---|
| `CreneauTemplate` | `jour`, `heure_debut`, `heure_fin`, `duree_prevue_minutes`, `GRANULARITE_MINUTES=1`, `normaliser`, `_calculer_duree_minutes`, `clean`, `save(full_clean)`, `duree_heures` | **`UniqueConstraint (jour,heure_debut,heure_fin)` `uniq_creneau_template_jour_horaires`**, index ; `heure_fin>heure_debut`. |
| `EmploiDuTemps` | `annee_academique`→`scolarite.AnneeAcademique` **PROTECT**, `population_type`, `population_id`, `population_denominateur`, `titre`, `statut`, `semaine_debut`, `semaine_fin`, `rentree`, `cree_par`, `version`, `motif_modification`, `valide_par/le`, `publie_par/le`, `empreinte` SHA-256, `created_at`,`updated_at`, `population_label`, `clean` | **unique `(annee_academique,population_type,population_id,version)`**, indexes, `clean`, **versionnage clonage non écrasement**, `PROTECT`, `SET_NULL`. |
| `AffectationCreneau` | `emploi_du_temps`→EDT **CASCADE**, `creneau_template`→CT **PROTECT**, `semaine_debut/fin`, `salle_nom`,`salle`→`formations.RefSalle` **PROTECT**, `formation`→`formations.RefFormation` **PROTECT**, `groupe`→`scolarite.Groupe` **PROTECT**, `enseignant_id` (**entier simple, pas FK**), `formateur`→`formations.Formateur` **PROTECT**, `enseignant_nom`, `nature` (`COURS/TD/TP/EVALUATION/REMPLACEMENT/AUTRE`), `intitule`, `commentaire`, `ecue`→`scolarite.ECUE` **PROTECT**, `affectation_pedagogique`→`scolarite.AffectationPedagogique` **PROTECT**, `actif`, `date_seance`, `cle_occurrence_v2` unique, `minute_debut/fin`, `revision_calendrier`, `cree_par`, `created_at`,`updated_at` | indexes, **`CheckConstraint`** `(date_seance null | semaine_debut=semaine_fin)`, `(minutes null | 0≤d<f≤1440)`, partial `actif+date`, `registre_seance` OneToOne, **`presences.Pointage.seance_edt`** FK (PROTECT concept), `ProtectedError`. |
| `ConflitCreneau` | `emploi_du_temps`→EDT **CASCADE**, `type_conflit`, `description`, `lignes_creneaux` JSON, `recalcule_le`, `actif`, `signale_par`, `created_at` | indexes. |
| `DisponibiliteHoraire` | `jour`, heures, `statut`, `nature`, `formateur`/`salle`..., `motif`, `actif`... | **contrainte FORTE vs souple** `INDISPONIBLE` vs `PREFERENCE` vs `DISPONIBLE`. |
| `InscriptionImportee` | import inscrits externe, `matricule`,`nom`,`formation`,`niveau`, alias insensibles accents/casse, `journal`,`synthese`, `InscriptionImporteeAdmin` | **`POST /lmd/import/inscrits/`**, `analyser/`, `synthese/`, `journal/`, **CSV/XLSX idempotent**, `modele-import-inscrits.csv`. |
| `CampagneGeneration` | `annee_academique`→AN **PROTECT**, `libelle`, `semaines` JSON, `perimetre` JSON, `parametres` JSON, `statut` `Statut` (9), `bilan`,`anomalies`,`statistiques`, `cree_par`, `demarree_le`,`terminee_le`, `version`..., **unique `(annee_academique,libelle)`** | `TRANSITIONS` `edts.moteur.campagnes`, `marquer_pret`, `Statut`, `ExecutionCampagne`, **`select_for_update`**, orphelin `AGE_MIN_ORPHELINE_S=120`, `_EXECUTIONS_ACTIVES`, `_VERROU_REGISTRE`, `demarrer_campagne`, async `202`. **Statuts : BROUILLON→VALIDATION_DONNEES→PRET→EN_COURS→TERMINE/TERMINE_AVEC_ANOMALIES/ECHEC→VALIDE→PUBLIE** ; `PUBLIE` figé ; `TERMINE→VALIDE/EN_COURS`, `TERMINE_AVEC_ANOMALIES→EN_COURS`, `ECHEC→EN_COURS/BROUILLON`, `VALIDATION_DONNEES→PRET/BROUILLON`. **CONTRADiction doc audit prior : `TERMINE_AVEC_ANOMALIES→VALIDE` décrit mais le code s'arrête à `EN_COURS` sans passage automatique vers `VALIDE` ; tout retour vers `VALIDE` nécessite une décision manuelle ou un workflow supplémentaire. Voir contradictions G3.** |
| `ExecutionCampagne` | `campagne`→CG **CASCADE**, `numero`, `statut`, `lance_par`,`demarre_le`,`termine_le`,`duree_ms`,`bilan`,`anomalies`,`statistiques`,`erreur`, **unique `(campagne,numero)`** | historique ordonné jamais écrasé ; `BROUILLON→EN_COURS→TERMINE→VALIDE/PUBLIE`. |
| `PolitiqueContraintesSouples` | ligne unique pk=1 ; `actives` **`False` défaut** ; `max_heures_consecutives=4`,`max_heures_par_jour=8`,`tolerance_minutes=15`,`pause_debut=11:45`,`pause_fin=13:30`,`poids_trou=1`,`poids_consecutif=2`,`poids_surcharge=3` ; `charger`,`en_politique`,`resume` | `PolitiqueContraintesSouplesAdmin`, `moteur/contraintes`, `regler_contraintes_souples`. **Contradiction doc : racine `AUDIT...` `actives=true`, code `actives=False`.** note : décision du 30/10/2026 visant `actives=true` n'a **pas été appliquée** dans le code ; la valeur par défaut reste `False`. Voir contradictions G16. |

### 5.2 `backend/edts/models_fondations.py`

`RevisionCalendrier`, `PeriodeAcademique`, `ExecutionLigne`, `VerrouJour`. (Lot fondations ; `motif`, `revision`, `verrou`.) `VerrouJour` verrou. `PeriodeAcademique`. `ExecutionLigne`. (`backend/edts/models_fondations.py`.)

### 5.3 `backend/edts/models_interop.py` — tables `gi_*`

**`SeanceRegistre` `gi_seance_registre`** : `uuid` permanent ; `affectation` OneToOne **SET_NULL** ; `cle_metier` unique SHA-256 (année,semestre,groupe,ECUE/UE,type ; jamais horaire/salle/enseignant) ; `statut` `BROUILLON/SIMULATION/EN_ATTENTE_VALIDATION/VALIDEE/PUBLIEE/MODIFIEE/ANNULEE/TERMINEE` ; `version` ; `publie_le/par` ; `motif_annulation` ; `seance_origine` self ; `cree_par`/`modifie_par` ; **`peut_ouvrir_session_presence` ⇔ PUBLIEE/MODIFIEE** ; index `(statut,publie_le)`. 
**`peut_ouvrir_session_presence` ⇔ PUBLIEE/MODIFIEE mais retourne `False` pour séances v2 `cle_occurrence_v2`/`date_seance` (échec fermé, pas de flux d'attestation ; v2 non badgeables).** 
**`SeanceHistorique` `gi_seance_historique`.** **`SeanceEvenement` `gi_seance_evenement`.** **`SalleGeolocalisation` `gi_salle_geolocalisation`** →`formations.RefSalle`. **`SeanceInstantaneAttendus` `gi_seance_instantane`.** 
**Règles doc `INTEGRATION-PRESENCES.md` :** identité UUID conservée ; modification après publication `MODIFIEE`+version+historique+événement ; annulation motivée terminale ; reprogrammation nouvelle séance `seance_origine` ; **suppression physique interdite si pointage** ; `PUBLIEE/MODIFIEE→TERMINEE` ; `ProtectedError`. `get-injs-app/README` `gi_*` migration `edts/0010`. **`PRESENCE` produit aucun pointage/QR/stat.** 

---

## 6. Migrations `backend/edts/migrations`

**13 fichiers `0001..0013`.** `0008`+ tables interop ; `0010` `gi_*` (cf README) ; fondations ; contraintes (`CreneauTemplate`, `AffectationCreneau CheckConstraint`, `EmploiDuTemps unique`, `ExecutionCampagne unique`, `CampagneGeneration unique`...). **NON VÉRIFIABLE** reverse safe / `migrate` PG rejoué sans lire chaque migration ; **aucune modification en Mission 1.** **Données historiques préservation → Mission 5 doc 11** (additif, backup, non destructif). **`historique` `SeanceHistorique`, `SeanceEvenement`, `SeanceInstantaneAttendus`.** note G9 : les migrations `0010` ajoutent les tables `gi_*` (`SeanceRegistre`, `SeanceHistorique`, `SeanceEvenement`, `SalleGeolocalisation`, etc.) ; leur passage inverse (down) n'a **pas été validé** comme safe sans restauration complète sur instance PG distincte ayant conservé les données initiales. Voir contradictions G9. |

---

## 7. URLs GET INJS (`backend/edts/urls.py`, monté `/api/edts/` + `/api/timetable/`)

**Route listing vérifié.** `urlpatterns` + `urlpatterns_lmd` + interop. `no app_name`. **Référentiel horaire :** `creneaux-types/`,`creneaux-types/<pk>/`. **EDT workflow :** `emplois/`,`emplois/<pk>/`,`.../soumettre/`,`.../valider/`,`.../publier/`,`.../depublier/`,`.../archiver/`,`.../generer/`,`.../grille/`,`.../export.csv/`,`.../conflits/`. **Placements :** `affectations/`,`affectations/<pk>/`,`affectations/<pk>/deplacer/`. **Conflits :** `conflits/`,`conflits/<pk>/resoudre/`. **Lecture/annuaires :** `publics/`,`referentiel-enseignants/`. 
**LMD (`lmd/`,`v2/`,`campagnes/`,`simulations/`,`interop`...) :** `lmd/audit/`,`lmd/constraints/`,`lmd/versions/`,`lmd/availability/teachers/`,`lmd/availability/rooms/`,`lmd/slots/`,`lmd/import/inscrits/`,`.../analyser/`,`.../synthese/`,`.../journal/`,`lmd/inscrits/`,`lmd/referentiels/`,`lmd/dimensionnement/`,`.../constituer/`,`lmd/generate-annee/`,`lmd/conception/`,`lmd/generate/`,`lmd/generate-coordinated/`,`lmd/<pk>/validate/`,`.../publish/`,`.../audit/`,`.../result/`,`.../grille/`,`.../export.pdf/`,`.../export.xlsx/`,`lmd/items/<pk>/move/`,`.../cancel/`,`simulations/ressources/`,`simulations/`,`simulations/<pk>/accepter/`,**`campagnes/`**,`campagnes/historique/`,`campagnes/<pk>/`,`.../demarrer/`,`.../statut/`,`.../resultat/`,**`.../donnees-pretes/`** (NON `donnees-pretres`),`.../valider/`,`.../publier/`,**`v2/bench/simuler-ligne/`**,`.../placer-ligne/`,`.../executions/<pk>/`. 
**Interop Présences QR (`interop/`, pas de pointage accepté ici ; alias `/api/timetable/interop/` ; cf `INTEGRATION-PRESENCES.md`) :** `interop/seances-publiees/`,`interop/seances/<uuid>/`,`.../etudiants-attendus/`,`.../instantane/`,`.../transition/`,`interop/emplois/<pk>/reconcilier/`,`interop/salles-geolocalisation/`,`interop/evenements/`. 
**Pas SSO.** `IsEdtReadOnlyOrPlanification`, `IsEdtPlanification`, `IsEdtValidation`, `IsAuthenticated`. **Erreurs métier 404/409/422, jamais 500** (campagnes doc + code `TransitionRefusee`,`ValidationBloquante`,`PublicationIncomplete`,`AucunEdt...`,`CampagneDeja...`,`AnneeAcademiqueIntrouvable`,`CampagneIntrouvable`,`TRANSITION_REFUSEE`,`CAMPAGNE_DEJA_EN_COURS`,`AUCUN_EDT_A_VALIDER/A_PUBLIER`,`PUBLICATION_INCOMPLETE`,`VALIDATION_BLOQUANTE`...). **Idempotence `empreinte`, `cle_occurrence_v2`, `cle_metier`, `reconcilier`.**

---

## 8. API GET INJS — fonctions & logique métier (evidence)

**`api.py`** historique : `creneaux_types_api`, `creneau_template_detail_api`, `emplois_du_temps_api`, `emploi_du_temps_detail_api`, `emploi_du_temps_soumettre_api`, `emploi_du_temps_valider_api`, `emploi_du_temps_publier_api`, `emploi_du_temps_depublier_api`, `emploi_du_temps_archiver_api`, `emploi_du_temps_generer_api`, `emploi_du_temps_grille_api`, `emploi_du_temps_export_api`, `emploi_du_temps_detecter_conflits_api`, `affectations_api`, `affectation_detail_api`, `affectation_deplacer_api`, `conflits_api`, `conflit_resoudre_api`, `edt_publics_api`, `referentiel_enseignants_api`. 
**`api_getinjs.py`** : `analyser_import_api`, `importer_inscrits_api`, `synthese_import_api`, `journal_imports_api`, `inscrits_population_api`, `referentiels_api`, `dimensionnement_api`, `constituer_groupes_api`, `generate_annee_api`, `conception_api`, `simulation_ressources_api`, `simulation_creer_api`, `simulation_accepter_api`, `campagnes_api`, `historique_generations_api`, `campagne_detail_api`, `campagne_demarrer_api`, `campagne_statut_api`, `campagne_resultat_api`, `campagne_donnees_pretes_api`, `campagne_valider_api`, `campagne_publier_api`. 
**`api_lmd.py`** : `audit_api`, `contraintes_api`, `versions_api`, `disponibilites_enseignants_api`, `disponibilites_salles_api`, `slots_api`, `generate_api`, `generate_coordinated_api`, `validate_api`, `publish_api`, `edt_audit_api`, `result_api`, `grille_api`, `export_pdf_api`, `export_xlsx_api`, `item_move_api`, `item_cancel_api`. 
**`api_interop.py`** : `seances_publiees_api`, `seance_detail_api`, `seance_etudiants_attendus_api`, `seance_instantane_api`, `seance_transition_api`, `emploi_reconcilier_api`, `salles_geolocalisation_api`, `evenements_api`. 
**`api_v2_experimental.py`** (`v2/bench`, façade isolée jamais bascule implicite) : `simuler_ligne_api`, `placer_ligne_api`, `execution_etat_api`. 
**`services.py`** + `moteur`. **Permissions §4.** `protected` `ProtectedError`. `@transaction.atomic`, `select_for_update`, `empreinte`. 

---

## 9. Moteur GET INJS (`edts/moteur/`)

`orchestration`, `generation`, `contraintes`, `validation`, `publication`, `campagnes`, `campagnes_v2`, `annee`, `besoins`, `besoins_maquette`, `constitution`, `dimensionnement`, `calendrier_previsionnel`, `calendrier_v2`, `canevas_officiel`, `identifiants`, `import_inscrits`, `interop_presences`, `occupation_v2`, `planification_v2`, `application_v2`, `qr_v2`. **Python pur déterministe.** `CreneauTemplate.normaliser`. `empreinte` SHA-256 idempotence. **`PolitiqueContraintesSouples` : ligne unique pk=1, `actives=False` par défaut (doc + code), `max_heures_consecutives=4`, `max_heures_par_jour=8`, `tolerance_minutes=15`, `pause_debut=11:45`/`pause_fin=13:30`, `poids_*=1/2/3`, `charger`, `en_politique` ; `contraintes souples`, C1→C10 dures. NOTE contradiction : `AUDIT_GET_INJS_APP.md` racine dit `actives=true`, code dit `actives=False`.** 
**Contraintes `C1→C10` dures (`C1_CONFLIT_ENSEIGNANT`,`C2_CONFLIT_GROUPE`,`C3_CONFLIT_SALLE`,`C4_CAPACITE`,`C5_DISPONIBILITE_ENSEIGNANT`,`C6_DISPONIBILITE_SALLE`,`C7_COMPATIBILITE_SALLE`,`C8_COHERENCE_PEDAGOGIQUE`,`C9_CALENDRIER`,`C10_VOLUME`) + souples `TROU_HORAIRE`,`PLUS_DE_X_HEURES_CONSECUTIVES`,`SURCHARGE_JOURNALIERE`,`PREFERENCE_ENSEIGNANT_NON_RESPECTEE`,`SALLE_SUR_DIMENSIONNEE`,`CONTEXTE_PEDAGOGIQUE_INCOMPLET`.** `DisponibiliteHoraire.INDISPONIBLE` dure vs `PREFERENCE` souple. `canevas officiel` `JOURS_OFFICIELS` LUNDI..SAMEDI 4×2h pause 11:45–13:30 =24 `m` `canevas_officiel`, `comparer_canevas`. **Moteur Python déterministe avec backtracking borné + `budget`, PAS OR-Tools ; `GENERATION_*`,`MOTIF_*`,`P0_CALENDRIER_INVALIDE`,`CANEVAS_*`.** `PolitiqueContraintesSouples`. `contraintes FORTE vs souple`. `TermineAvecAnomalies`. `canevas_officiel`. `besoins_maquette`. `maquette`. **Précisions §12 contradictions ; profondeur `03` audit GET INJS antérieur + `dossier_trvx/Audit...refonte`.** **CONFORME AVEC RÉSERVES.** (Doc 1 SYGET §12.2 contraste avec moteur SYGET.)

---

## 10. Frontend GET INJS (`frontend/src/pages/getinjs`, `/edt`, `/get-injs-app`)

**React.** `App.jsx` routes **`/get-injs-app`** `GET INJS APP` `OPERATION_VIEW_ROLES`, **`/edt`**, `/edt/presences` `EdtPresences`, `/edt/nouveau`, `/edt/conception`, `/edt/referentiels`, `/edt/etudiants-inscrits`, `/edt/import-etudiants`, `/edt/bench-v2` (`DEV`), `/edt/simulation`, `/edt/generation-annuelle`, `/edt/dimensionnement`, `/edt/campagnes`, `/edt/versions`, `/edt/audit`, `/edt/:edtId/affectation/nouveau`, `/edt/conflits`(links), `/cours`(lien), `/edt/getinjs`... + `EdtNew`,`AffectationNew`,`CoursLmd`,`EcranUeEcue`,`DecisionsPedagogiques`,`FicheAuditeur`,`FicheFormateur`,`FormationDetail`,`FormationsLmd`,`Evaluation*`,`DashboardEngineView`,`EcranGenerique`... 

**Pages `getinjs/` (AuditDonnees, BenchV2, CampagnesGeneration, Conception, Dimensionnement, EtudiantsInscrits, GenerationAnnuelle, GetInjsApp, ImportEtudiants, Referentiels, Simulation, VersionsPublication + tests `*.test.jsx`).** 

### 10.1 Menus GET INJS vérifiés (`GetInjsApp.jsx`)

- **En-tête :** lien **Audit données** → `/edt/audit` (`giapp-pill`), bouton **Génération annuelle** → `/edt/generation-annuelle`, lien **Ouvrir l'EDT** → `/edt`. 
- **Parcours étapes (`etape.chemin`, `giapp-etape`) :** `/edt/referentiels`, `/edt/generation-annuelle`, `/cours`, `/edt/simulation`, `/edt/campagnes`, `/edt`. (« référentiels », « génération », « cours », « simulation », « campagnes », « emploi du temps ».)
- **Ouvrir le moteur** → `/edt/campagnes`. 
- **Pied :** **Ouvrir l'EDT** → `/edt`, **Conflits** → `/edt/conflits`, **Génération annuelle** → `/edt/generation-annuelle`, **Présences** → `/edt/presences` (`data-testid=ouvrir-presences`), **Conception** → `/edt/conception`. 
- **Routes `App.jsx`** listées §10. **RBAC `OPERATION_VIEW_ROLES`, `capacite module web action operationnel`, `ProtectedRoute`.** 
**Mission 2 (doc 3) rendra l'inventaire SYGET exhaustif** ; ce §10 recense **GET INJS** pour l'audit remplacement. `Conception-GET-INJS` servie API. **`export_menus` SYGET** séparé. 

---

## 11. Dépendances GET INJS

- **INJS LMD :** `scolarite.AnneeAcademique`, `scolarite.ECUE`, `scolarite.AffectationPedagogique`, `formations.*`, `groupes.*`, `referentiels.*`, `ressources_humaines.*`, `parametres.*`, `settings.AUTH_USER_MODEL`, `referentiel_injs`, `habilitations`. **Référentiel INJS maître ; GET INJS ne duplique pas.** `get-injs-app/data/referentiel.json` snapshot. `scolarite` LMD JOE `DossierSystèmeLMDJOE`. 
- **Présences QR (backend `presences` + `qr_badge_mobile` Flutter) :** 
  - **Chemin partagé-DB :** `presences.Pointage.seance_edt → edts.AffectationCreneau`, `formations.SessionModule` legacy séparé, `AuditLog`, `EncadrantSeance`, `formations.Participant`, `formations.QRToken`, `formations.RefSalle`, `Parametre`, `Pointage.Statut`/`StatutAssiduite`, `CODES_NORMALISES`, `ACTIONS_RECOMMANDEES`, `EDT→SÉANCE→ÉMARGEMENT→JUSTIFICATION→CLÔTURE`, auto-close, heartbeat, geofence, offline, rattrapage. `backend/presences/seances_edt_*`, `geofence`, `heartbeat_sanctions`, `offline_cache`, `rattrapage_*`, `admin_rattrapage_badgeage`, `bulk_force_auditeurs`, `participant_scope`, `stats_*`, `duree`, `notes_exports`, `test_seances_edt*`. 
  - **Chemin API `gi_*` :** `INTEGRATION-PRESENCES.md`, `/api/edts/interop/*`, `SeanceRegistre`, `SeanceHistorique`, `SeanceEvenement`, `SeanceInstantaneAttendus`, `SalleGeolocalisation`, `peut_ouvrir_session_presence`, `Seance...→`**`PUBLIEE/MODIFIEE`**, `ProtectedError`, **alias `/api/timetable/interop/`**. 
  - **`formations.QRToken`** (app `formations`, `seance_edt`→`AffectationCreneau`, `session`→`SessionModule`, `token` UUID, `actif`,`expire_at`, `is_valid`/`is_expired`, révocation), `formations.SessionModule` legacy, `scolarite.AffectationGroupe`, `presences.Pointage`, `presences.EncadrantSeance`, `presences.AuditLog`, `presences.DeviceBinding`, `presences.Rattrapage`, `presences.NotificationAbsence`, `formations.RefSite`. 
  - **Pas de webhook, pas de `SyncOutbox` dans `backend` (`edts`+`presences`).** `edts.SeanceEvenement` **append-only** + **pull `GET /api/edts/interop/evenements/?apres=&non_consommes=1`** (max 200) ; `consomme`. `SyncOutboxEvent` (+ `SeancePublicationRegistry`+`Outbox*` HMAC Push) **uniquement dans le projet autonome `SYGET-INJS`**, **pas dans `backend`**. `gi_seance_evenement` ≠ `SyncOutboxEvent`. **Mission 3 doc 5-6 + Mission 4 doc 9 trancheront événements cible SYGET.** 
  - **Contradiction vérifiée :** Présences QR **dans ce monorepo** lit **`AffectationCreneau` + base partagée** et **n'interroge pas `gi_seance_registre`** ; le contrat `gi_*` API est **préparé/testé (14 tests)** mais **Présences QR prod externe NON VÉRIFIABLE** ; README appelle Présences QR « **futur module** » tout en ayant `backend/presences`. **Mission 4 doc 10 tranchera le modèle canonique cible.** 
  - **Présences QR reste maître QR/pointage/retard/absence/justification.** `PRESENCE...` GET ne produit rien. 
- **SYGET séparé** : `SYGET-INJS` autonome + **`SYGET_INTEROP_API_TOKEN`** + **`PRESENCES_QR_*` HMAC** + `/api/interop/` ; **API only, pas DB partagée** cible. GET INJS remplacé **n'ajoute pas** 2e système. 
- **DossierSystèmeLMDJOE, dossier_trvx, Audit-SYGET, livrables, rapports :** référentiels/documents, **pas runtime**. 

---

## 12. Contradictions & lacunes GET INJS (NON CONFORME / NON VÉRIFIABLE)

| # | Sujet | A | B | Statut |
|---|---|---|---|---|
| G1 | **Socle** | prompt Next.js/Drizzle | réel **Django+DRF+React `edts`+`/edt`** ; prototype C **Next.js non câblé** | NON CONFORME doc / CONFORME réel |
| G2 | `donnees-pretes` | audit racine `donnees-pretres` | code **`donnees-pretes/`** `name edt-campagne-donnees-pretes` | contradiction |
| G3 | `TERMINE_AVEC_ANOMALIES` | audit `→VALIDE` relance | code `→EN_COURS`, **jamais `VALIDE`** `jamais valider un lot partiel` | NON CONFORME doc |
| G4 | **Présences QR source séance** | `gi_seance_registre` contrat + `INTEGRATION-PRESENCES` | Présences QR monorepo **`AffectationCreneau` + base partagée** | CONFORME AVEC RÉSERVES |
| G5 | **Présences QR status** | `PUBLIEE/MODIFIEE` | `peut_ouvrir_session_presence`, `SeanceRegistre.Statut`, `EDT_STATUT`, `SeanceRegistre` vs `AffectationCreneau` | NON VÉRIFIABLE runtime |
| G6 | **API timetable alias** | `/api/edts/` + `/api/timetable/` + `/interop` alias `/api/timetable/interop/` | `urls` monté deux fois + doc | CONFORME |
| G7 | **Permissions DFRC** | audit historique `DFRC` littéral | code `IsDFRC→ADMIN,INJS_ADMIN,CHEF_INJS_ADMIN`, `PLANIFICATION_ROLES`..., « supprimé code mort » | corrigé |
| G8 | **`v2`** | `api_v2_experimental`, `campagnes_v2`,`occupation_v2`,`planification_v2`,`application_v2`,`qr_v2`,`calendrier_v2` | façade **non bascule implicite**, `DEV bench` | CONFORME AVEC RÉSERVES |
| G9 | **`gi_*` migration** | `0010`, `get-injs-app` `gi_*`, `SeanceRegistre`... | `models_interop`, 13 migrations ; **reverse NON VÉRIFIABLE** | CONFORME AVEC RÉSERVES |
| G10 | **Git** | `JCKOUASSI/backend-injs2026` | `edts` non repo ; racine non git ; **branche/commit edts NON VÉRIFIABLE** | NON VÉRIFIABLE |
| G11 | **`get-injs-app`** | `get-injs-app/` GET INJS app | **docs-only** ; app=`edts` ; `get-injs-app` racine + `get-injs-app` nested C | NON CONFORME doc / CONFORME réel |
| G12 | **Routes détaillées prior** | audits `livrables` `GET-INJS...`, `Conception` | **listing code `edts/urls.py` vérifié** ; `GET-INJS...` non re-vérifié ligne à ligne | CONFORME AVEC RÉSERVES |
| G13 | **Historique** | `SeanceHistorique`,`SeanceEvenement`,`ExecutionCampagne`,`SeancePublicationRegistry` (SYGET) | **historisation non rejouée, données prod NON VÉRIFIABLE** ; **Mission 5 préserver** | NON VÉRIFIABLE |
| G15 | **Présences QR transport** | `INTEGRATION-PRESENCES` : `gi_seance_evenement`, contrat `/api/edts/interop/*`, `SyncOutboxEvent`... | backend Présences QR lit `AffectationCreneau` ; **no webhook/no `SyncOutbox` dans `backend`** ; `gi_seance_evenement` pull ; `SyncOutboxEvent` **only SYGET-INJS** | CONFORME AVEC RÉSERVES |
| G16 | **`PolitiqueContraintesSouples.actives`** | `AUDIT_GET_INJS_APP.md` racine `actives=true` + décision 2026-10-30 | code `actives=False` défaut `en_politique`, `regler_contraintes_souples` | contradiction |
| G17 | **`peut_ouvrir_session_presence`** | doc `PUBLIEE/MODIFIEE` | **v2 `cle_occurrence_v2`/`date_seance`→`False`**, échec fermé, pas d'attestation ; v2 non badgeables | CONFORME AVEC RÉSERVES |
| G14 | **`CreneauTemplate` vs SYGET `Salle`/séances** ; **`AffectationCreneau` vs `Seance`** | GET INJS `CreneauTemplate`+`AffectationCreneau`+`gi_*` | SYGET `Seance`+`SeancePublicationRegistry`, **pas `gi_*`, pas `CreneauTemplate`** | CONFORME ; mapping Mission 4 |
**Aucune contradiction masquée. Aucune feature inventée.**

---

## 13. Anomalies GET INJS (P0-P4, non exhaustif ; non modifié)

**P0/P1 (audit antérieur + vérifié) :** pas SSO ; permissions **`PLANIFICATION_ROLES` vs `VALIDATION_ROLES`** à confirmer ; **Présences QR base partagée vs API `gi_*`** ; `ProtectedError` ; `CASCADE` EDT→Affectation ; `CASCADE` EDT→Conflit ; `PROTECT` référentiels ; `SeanceRegistre.affectation SET_NULL` ; **no 2nd system target** ; docs contradictions G1-G17 ; `formations.SessionModule` legacy ; `AffectationCreneau` Présences QR lecture ; `get-injs-app` confusion. 
**Moteur/campagnes :** `TRANSITIONS`, `TERMINE_AVEC_ANOMALIES`, `PUBLIE figé`, `select_for_update`, orphelin, `empreinte`, `cle_metier`, `cle_occurrence`, `CheckConstraint`, `PolitiqueContraintesSouples`, `canevas`, `besoins`, `Indisponibilité`, `CM/TD/TP`, `not_before`, conflits... (`AUDIT-SYGET` contraste SYGET ; `dossier_trvx/Audit...refonte`, `livrables/GET-INJS-REFONTE-*`, `RAPPORT-MOTEUR-GETINJS2026`, `MATRICE TECHNIQUE...`). 
**NON VÉRIFIABLE :** données prod GET INJS, `gi_*` remplies, `AffectationCreneau` pointages réels, `Présences QR` runtime, Flutter, `OPERATION_VIEW_ROLES`, PG, CVE, tests rejoués, migrations reverse, `/api/health`, `api_token`, `SESSION`, `QR_SECRET`, `Conception` runtime, `export`, `bench v2`. 
**Statut global GET INJS : CONFORME AVEC RÉSERVES** (opérationnel + interop) / **NON CONFORME documentation socle + contradictions** / **NON VÉRIFIABLE runtime/prod**. **Audit remplacement §14.** 

---

## 14. Ce qui doit être REMPLACÉ, CONSERVÉ (référence/migration), ARCHIVÉ

**Précision cible mission :** SYGET **unique EDT** ; GET INJS **remplacé**, **pas 2e système opérationnel** ; **rien ne perd de fonctionnalité SYGET** ; **historique GET INJS préservé**. Mapping précis = **Mission 2 doc 4 `MATRICE_REMPLACEMENT_GETINJS_PAR_SYGET.md`** ; ici **principe**. (Il existe déjà une `MATRICE_REMPLACEMENT_GETINJS_PAR_SYGET.md` racine examinée + `AUDIT-SYGET/11/12/13`, **non réécrite** ; Mission 2 la produira vérifiée.)

### 14.1 REMPLACÉ par SYGET (plus opérationnel comme GET INJS)

- **Application `edts` opérationnelle comme système EDT** : `EmploiDuTemps` + `AffectationCreneau` + `CreneauTemplate` + `ConflitCreneau` + `CampagneGeneration` + `ExecutionCampagne` + `PolitiqueContraintesSouples` + `DisponibiliteHoraire` + `InscriptionImportee` + fondations + interop `gi_*` **comme interface de production** → remplacé par **`apps.seances.Seance`+`PlanningRun`+`apps.seances.planning`, `apps.formations`, `apps.groupes`, `apps.injs_lmd`, `apps.simulation`, `apps.parametrage`, `apps.referentiels`, `apps.auditeurs`**, **`SeancePublicationRegistry`+`SyncOutboxEvent`+`Outbox*`+`ExternalEntityMapping`**. 
- **Routes API `/api/edts/*` + `/api/timetable/*`** pour EDT (non `edts` SYGET) → SYGET `/api/interop/*` + `/api/*` (Mission 3 doc 6). **Pas 2e API EDT.** 
- **Frontend React GET INJS `/get-injs-app`,`/edt*`** pour gestion EDT → SYGET **complet conservé** (menus...). **`/edt/presences` reste Présences QR** + SYGET interop, pas GET INJS. 
- **Workflow GET `EDT_STATUT` + `Campagne` + `SeanceRegistre.Statut`** → mapping SYGET `SeancePublicationRegistry.StatutPublication` (Mission 4 doc 9). **Pas perte.** 
- **Moteur GET INJS v1+v2** → SYGET moteur **conservé**, pas remplacé par plus simple ; GET archivé. 
- **GET INJS `admin`** → SYGET admin Unfold + SYGET, pas GET admin. 

### 14.2 CONSERVÉ — comme **donnée historique / référence / contrat**, pas comme 2e système

- **Toutes données historiques `edts_*` + `gi_*`** : `EmploiDuTemps`, `AffectationCreneau`, `CreneauTemplate`, `ConflitCreneau`, `DisponibiliteHoraire`, `InscriptionImportee`, `CampagneGeneration`, `ExecutionCampagne`, `PolitiqueContraintesSouples`, `RevisionCalendrier`,`PeriodeAcademique`,`ExecutionLigne`,`VerrouJour`, `SeanceRegistre`,`SeanceHistorique`,`SeanceEvenement`,`SeanceInstantaneAttendus`,`SalleGeolocalisation`. **Préserver intégralement (§ Mission 5 : additif, backup, non destructif, lecture seule).** 
- **Historiques `SeanceHistorique`,`SeanceEvenement`,`ExecutionCampagne`,`ConflitCreneau`,`AuditLog`...** + SYGET `SeancePublicationRegistry`,`SyncOutboxEvent`,`PlanningAuditLog`,`PlanningRun`,`Seance...snapshot`. 
- **`cle_metier`,`cle_occurrence`,`empreinte`,`uuid`,`seance_origine`,`seance_uuid`,`cle_logique`,`version`,`motif`,`bilan`,`anomalies`,`statistiques`,`snapshot`.** 
- **Contrats `get-injs-app/INTEGRATION-PRESENCES.md`, `Conception-GET-INJS.txt`, `PROMPT-MAITRE`, `docs`, `livrables/GET-INJS-*`, `gi_*`, `/api/edts/interop/*`.** 
- **Référentiels INJS non dupliqués.** **Présences QR non remplacé.** 

### 14.3 ARCHIVÉ

- **`dossier_trvx/develop-get-injs-timetable-module` (prototype Next.js/Drizzle C)** archivé, **non câblé**, **non 2e système**. 
- **`get-injs-app/` docs-only B** archivé comme référence, app réelle `edts`. 
- **Anciennes `AUDIT*`,`livrables`,`rapports`,`Conception`,`dossier_trvx`,`Audit-SYGET`,`SYGET-INJS/AUDIT-SYGET`,`docs/archives`,`.tmp`,`artifacts`,`logs`.** 
- **`formations.SessionModule` legacy** Présences QR **non remplacé ici** mais `EDT→SÉANCE` prioritaire ; **non touché** (Présences QR maître). 
- **GET INJS app** archivé **lecture seule** après migration (Mission 5), **pas maintenu**. 
**`Ne pas maintenir GET INJS comme second système opérationnel`. `Ne pas reconstruire SYGET`. `Ne pas simplifier.` `Préserver données historiques.`**

---

## 15. Recommandations pour Mission 2-5 (non appliquées)

- **Mission 2 doc 3+4 :** inventorier **tous** menus SYGET + GET INJS ; correspondance chaque fonctionnalité GET → SYGET/institutionnel ; écarts ; sans équivalent. **Aucun menu omis.** `GET INJS APP` home + `edt*` + `edts` API + `gi_*` + `Campagne*` + `simulation` + `dimensionnement` + `referentiels` + `presences`... 
- **Mission 3 doc 5-7 :** architecture **INJS LMD maître**, **SYGET unique EDT**, **Présences QR maître**, **API sécurisées synchrones + événementiel outbox**, **SSO/OIDC** (GET actuellement pas SSO ; SYGET pas SSO), `SYGET_INTEROP_API_TOKEN`, HMAC, pas DB partagée cible, `PRESENCES_QR`, `INJS_LMD`. 
- **Mission 4 doc 8-10 :** mapping `AnneeAcademique`,`Filiere`,`Parcours`,`Niveau`,`Semestre`,`Groupe`,`Auditeur`,`Formateur`,`Salle`,`UE`,`ECUE`,`Module`,`Formation`,`Maquette`,`ECUE↔Module`,`AffectationPedagogique`,`RefSalle`,`CreneauTemplate`,`AffectationCreneau`,`Seance`,`SeanceRegistre`,`gi_*`,`Cle_metier`,`cle_logique`,`scolarite`,`PRESENCES`, `EmploiDuTemps`,`FormateurProfilLMD`,`SalleProfilINJS`,`ExternalEntityMapping`,`Indisponibilite`,... ; sync séances ; Présences QR canonique ; **modèle `AffectationCreneau` vs `SeancePublicationRegistry` trancher.** 
- **Mission 5 doc 11 :** **migration additive, backup, restauration testée, aucune suppression destructive, `edts_*`+`gi_*`→SYGET, `ExternalEntityMapping`, `SeanceRegistre`→`SeancePublicationRegistry`, `SeanceHistorique`→..., historique Présences, `ProtectedError`, bascule read-only GET, rollback.** 
- **Mission 6 doc 12 :** tests E2E remplacement + non-régression SYGET + GET + Présences QR + SSO + API + sync + sécurité + perf + Flutter. 

---

## 16. Registre de preuves GET INJS (non exhaustif)

**Code :** `/Users/jckouassi/injslmd-112026/backend/edts/{models,models_fondations,models_interop,urls,api,api_getinjs,api_lmd,api_interop,api_v2_experimental,permissions,services,apps,admin}.py`, `migrations/0001..0013`, `moteur/*`, `tests/*`, `docs/Conception-GET-INJS.txt`. 
**INJS LMD :** `backend/config`, `backend/scolarite`, `backend/formations`, `backend/groupes`, `backend/presences`, `backend/referentiels`, `backend/referentiel_injs`, `backend/ressources_humaines`, `backend/parametres`, `backend/authentication`. 
**Présences QR :** `backend/presences/{models,seances_edt_api,seances_edt_services,geofence,heartbeat_sanctions,offline_cache,rattrapage_*,participant_scope,stats_*,duree,notes_exports,serializers,urls,views}.py`, `qr_badge_mobile/`, `dossier_trvx/qr-presence-tracking-system`, `Manuel_jeu_PrésencesQR2026`, `backend/presences/test_seances_edt*`. 
**Docs GET :** `get-injs-app/{README,INTEGRATION-PRESENCES,CONTRAT...,PROMPT-MAITRE-GET-INJS,Conception-GET-INJS}.md`, `get-injs-app/data/referentiel.json`, `Conception-GET-INJS.txt`, `dossier_trvx/GET-INJS...`, `dossier_trvx/Audit et Travaux de refonte du moteur de GET INJS APP.txt`, `dossier_trvx/PHASE*`, `dossier_trvx/MATRICE TECHNIQUE...`, `livrables/GET-INJS-*`, `rapports/RAPPORT-*GETINJS*`, `rapports/RAPPORT-FINAL-GETINJS.md`, `RAPPORT-MOTEUR-GETINJS2026.md`, `AUDIT_GET_INJS_APP.md`, `MATRICE_REMPLACEMENT_GETINJS_PAR_SYGET.md`, `get-injs-app/...`. 
**Frontend :** `frontend/src/App.jsx`, `frontend/src/pages/getinjs/*`, `frontend/src/pages/EdtPresences.jsx`, `frontend/src/pages/getinjs/GetInjsApp.jsx`. 
**Prototype non opérationnel :** `dossier_trvx/develop-get-injs-timetable-module`. 
**SYGET cible :** voir `AUDIT_COMPLET_SYGET.md` §22. 

**Commandes lecture seule :** `grep`, `sed`, `wc`, `ls`, `cat`, `find`, `git`, `curl`. **Rien n'a été écrit/modifié.**

---

## 17. Synthèse Mission 1 livrable 2

- **GET INJS opérationnel = `backend/edts` (Django `edts`, Django 5.1.4+DRF 3.15.2, INJS LMD), React `/get-injs-app`,`/edt*`, API `/api/edts/*`+`/api/timetable/*`, 18 modèles + `gi_*`, 13 migrations, moteur Python `moteur/`, permissions `IsEdt*`, Présences QR lien `AffectationCreneau` + contrat `gi_*`, statuts, campagnes, interop.** 
- **`get-injs-app/` racine = docs-only ; prototype `dossier_trvx/develop-get-injs-timetable-module` = non câblé archivé.** 
- **Contradictions G1-G17 (socle Next.js/Drizzle, `donnees-pretres`, `TERMINE...→VALIDE`, Présences QR source, etc.) NON CONFORME doc / NON VÉRIFIABLE runtime.** 
- **REMPLACÉ par SYGET ; CONSERVÉ historique/référence ; ARCHIVÉ prototype ; PAS 2e système ; PAS reconstruction ; PAS simplification ; historique GET INJS préservé.** 
- **Présences QR demeure ; SYGET séparé API-sécurisée cible.** 
- **Anomalies §13, décisions Mission 1 `RAPPORT_MISSION_1.md` + `AUDIT_COMPLET_SYGET.md` §20, preuves §16.** 
- **NON VÉRIFIABLE : prod `edts`, données historiques, `gi_*` réels, Présences QR runtime, Flutter, PG, CVE, tests rejoués, branche/commit `edts`, migration reverse.** 

*Fin AUDIT_GET_INJS_APP.md — Mission 1 livrable 2.*
