# ARCHITECTURE D'INTÉGRATION SYGET ↔ INJS LMD

**Mission 3, Livrable 5.** Architecture cible du **système unique** SYGET pour les emplois du temps, intégré à **INJS LMD** (maître des identités/inscriptions/étudiants/référentiels) et **Présences QR** (maître QR/pointage/retard/absence/justification), avec **remplacement de GET INJS APP** sans reconstruction ni perte. 
**Faits vérifiés (existant)** vs **recommandations (cible non appliquée)**. **Aucune modification.** Sources Mission 1-2 + `apps/injs_lmd`, `apps/seances`, `backend`, `backend/presences`, `qr_badge_mobile`, `get-injs-app`, `docs/syget_injs_lmd`, `docs/presences`, `SYGET-INJS/docs/openapi.yaml`. 

**Exigences reprises:** `INJS LMD reste maître des identités, inscriptions, étudiants et référentiels institutionnels.` `SYGET reste maître des emplois du temps, séances, contraintes, simulations, conflits, validations et publications.` `Présences QR reste maître du QR, des pointages, retards, absences et justifications.` `API sécurisées.` `Synchrones immédiates + événementiel fiable.` `Outbox, idempotence, révisions, accusés de réception, rejeu.` `Aucune connexion directe aux tables internes de l'autre application.`

---

## 1. Principes directeurs (cible)

1. **SYGET unique EDT**; GET INJS remplacé, **pas 2e système**, historique préservé, **non reconstruit, non simplifié**. 
2. **Maîtrise**: INJS LMD→identités/inscriptions/étudiants/référentiels; SYGET→EDT/séances/contraintes/simulations/conflits/validations/publications; Présences QR→QR/pointage/retard/absence/justification. 
3. **API only, no shared DB target**; `SYGET-INJS` séparé de `backend-injs2026`. **Pas accès direct tables** `edts_*`,`gi_*`,`apps.*`,`presences_*`. 
4. **Communication bidirectionnelle** SYGET↔INJS LMD + SYGET→Présences QR + callback Présences QR→SYGET + events. 
5. **Sécurité** OIDC SSO (doc 7) + service tokens + mTLS éventuel + HMAC + CSRF + RBAC scope + audit. 
6. **Sync reliable** `transactional outbox` + `events` + `idempotency_key` + `seance_version/revision` + `ack` + `retry` + `rejeu` + `quarantaine`. 

---

## 2. Contexte actuel (faits vérifiés, non cible)

- **SYGET-INJS** standalone Django `epdtinjs-abj`, PG prod/SQLite dev, `/api/interop`,`/api/openapi.yaml`, session + `SYGET_INTEROP_API_TOKEN`, `hmac`, `PRESENCES_QR_WEBHOOK`, `SyncOutboxEvent`, `SeancePublicationRegistry`, `Outbox*`, `ExternalEntityMapping`, `apps.injs_lmd`, `apps.seances`. `no OIDC`,`no shared DB`,`no Présences app`. 
- **INJS LMD `backend`** Django 5.1.4+DRF, `edts` GET INJS, `presences`, `scolarite`,`formations`,`referentiels`,`referentiel_injs`,`groupes`,`authentication`,`parametres`,`JWT` Présences, `Django session`. **GET INJS actuellement `edts`+`AffectationCreneau`+`gi_*`, Présences QR `AffectationCreneau` base partagée + `formations.QRToken`, no `SyncOutbox` `backend`, `SeanceEvenement` pull.** Cible no DB shared. 
- **Présences QR** `backend/presences`+Flutter `qr_badge_mobile`, `Pointage`,`QRToken`,`AuditLog`,`geofence`,`heartbeat`,`offline`,`rattrapage`,`EDT→SÉANCE→ÉMARGEMENT→JUSTIFICATION→CLÔTURE`, **`AffectationCreneau` `edts`** actuel. Cible consommer **SYGET canonique**. 
- **SYGET interop existante** `apps/injs_lmd`. `INJS_LMD_*`,`SYGET_INTEROP_API_TOKEN`,`PRESENCES_QR_*`, `@transaction.atomic`,`select_for_update`,`no outer transaction`,`hmac.compare_digest`,`X-Idempotency-Key`,`X-SYGET-Event-Type`,`X-SYGET-Signature`,`_ControleCsrfInterop`,`no redirect`,HTTPS,timeout. `SyncOutboxEvent`. **Lacunes: `INJS_LMD_API_TOKEN` lu pas injecté sortant; remote collection not automated; reprise outbox inerte; `ConsommateurOutboxPrototype` ni auth; no SSO; `PATCH allowed fields`; no distributed txn.** 

---

## 3. Architecture cible (composants & responsabilités)

```
┌──────────────────────────────────────────────────────────────────────────┐
│ INJS LMD (maître identités) │
│ scolarite.* / formations.* / referentiels / referentiel_injs / auth / IdP │
│ Années, Ecoles, Mentions, Filières, Parcours, Niveaux, Semestres, UE, │
│ ECUE, Maquettes, Groupes, Auditeurs/Étudiants, Inscriptions, Formateurs, │
│ Salles, Vagues, Grades,... (API sécurisée + events référentiels) │
└───────────────▲───────────────────────────────────────────┬───────────────┘
 │ SYNC référentiels + identités + inscriptions │ callbacks
 │ (synchrone GET + outbox INJS->SYGET) │ (events SYGET->INJS)
 ▼ ▼
┌──────────────────────────────────────────────────────────────────────────┐
│ SYGET-INJS (maître EDT) │
│ apps.parametrage apps.referentiels apps.formations apps.groupes │
│ apps.auditeurs apps.injs_lmd(mapping+mirror) │
│ apps.seances (Seance + PlanningService + planning.* + conflicts/overlap) │
│ apps.simulation (Scenario + dimensionnement; distinct moteur) │
│ apps.seances.PlanningRun/PlanningAuditLog + SeancePublicationRegistry │
│ SyncOutboxEvent + OutboxConsommateur/OutboxLivraison/OutboxAnomalie │
│ ExternalEntityMapping; verifier_seance_modifiable; atomic+select_for_up │
│ API /api/interop/* (+/api/*); OpenAPI; SSO/RBAC scope │
└───────────────▲───────────────────────────────────────────┬───────────────┘
 │ séances canoniques publiées + events │ notifier-pointage
 │ + etudiants-attendus + instantane │ + ack/reprise
 ▼ ▼
┌──────────────────────────────────────────────────────────────────────────┐
│ PRÉSENCES QR (maître présence) + Flutter │
│ backend.presences Pointage QRToken AuditLog EncadrantSeance DeviceBinding │
│ geofence heartbeat offline rattrapage absence justification clôture │
│ qr_badge_mobile (Flutter); consomme séances SYGET canoniques │
└──────────────────────────────────────────────────────────────────────────┘

 GET INJS APP: REMPLACÉ par SYGET; historique edts_* + gi_*
 + SeanceRegistre/SeanceHistorique/SeanceEvenement + Pointage...
 ARCHIVÉ LECTURE SEULE; pas 2e système; migration additive.
```

### 3.1 SYGET

8 apps + shared + config; serveur-rendu + API; `apps.seances` moteur; `apps.injs_lmd` interop; `SeancePublicationRegistry`; `SyncOutboxEvent`; `apps.simulation`. **GET INJS `edts` non monté cible.** 

### 3.2 INJS LMD

Maître referentiels + identités + inscriptions. `SYGET apps.injs_lmd` **mirror non destructif** + `ExternalEntityMapping` + `*ProfilLMD` + `*ProfilINJS`. `SYGET` n'écrit pas `scolarite` cible; INJS LMD pousse/lit via API; mapping doc8 Mission4. `backend/edts` (GET INJS) remplacé. Présences QR `backend/presences` séparé. 

### 3.3 Présences QR

`SYGET` source séance; `notifier-pointage`,`etudiants-attendus`,`instantane`,`CLOTUREE`,`quarantaine`,`etat_pointage`; `PRESENCES_QR_WEBHOOK`; `SYGET_INTEROP_API_TOKEN`. Présences QR `QRToken`,`Pointage`,`AuditLog`,`geofence`,`heartbeat`,`offline`,`rattrapage`,`absence`,`justification`,`Flutter`. **`Présences QR` no SYGET app.** 

### 3.4 GET INJS (à remplacer/archiver)

`backend/edts` `edts_*`,`gi_*`,`SeanceRegistre`,`SeanceEvenement`,`SeanceHistorique`,`Campagne`,`Execution`,`Conflit`,`Inscription`,`Dispo`,`SalleGeo`,`CreneauTemplate`,`Politique`,... **archivé read-only après migration Mission5; pas 2e système.** `formations.SessionModule` Présences QR legacy non remplacé ici mais `EDT→SÉANCE` prioritaire; **no touch.** 

---

## 4. Réseau

- **Interne:** INJS LMD `backend`, SYGET `SYGET-INJS`, Présences QR `backend/presences`, Flutter→Présences QR API. **Réseau privé/subnets séparés**, **pas DB partagée cible**. 
- **Endpoints HTTPS publics internes:** `INJS_LMD_BASE_URL`, `SYGET base`, `PRESENCES_QR base`. `PRESENCES_QR_WEBHOOK_URL` HTTPS no creds/fragment. `SYGET_INTEROP_API_TOKEN`,`INJS_LMD_API_TOKEN`,`PRESENCES_QR_WEBHOOK_SECRET`,`QR`,`HMAC`. 
- **CORS/iframe:** SYGET `DJANGO_ALLOW_IFRAME`,`DJANGO_IFRAME_COOKIES`,`PartitionedIframeCookiesMiddleware`,`SameSite=None+Secure`,`CSRF_TRUSTED_ORIGINS`. Cible no iframe si SSO. 
- **`GET /api/openapi.yaml`,`/api/health`,`/health`** recommandés `/api/interop` health (GET SYGET `GET /api/health` voisin GET INJS; SYGET no `/health` Mission1 -> ajouter cible). 
- **Proxy `SECURE_PROXY_SSL_HEADER`,`USE_X_FORWARDED_HOST`,`X_FRAME`,`HSTS`,`SECURE_SSL`.** 
- **No `GET INJS` `/api/edts` cible; remplacé `/api/interop`.** 

---

## 5. Échanges synchrones vs événementiels

### 5.1 Synchrones (immédiat)

- **INJS LMD→SYGET**: lecture référentiels/inscriptions/identités `INJSLMDConnectorClient` + `referentiel-injs` + `importer_referentiel_officiel_injs` + `reconcilier_etudiants` + `ImporterMaquette`, `ExternalEntityMapping`, **`@transaction.atomic`**. `INJS_LMD_API_TOKEN`. **Cible completer header `Authorization: Bearer`.** 
- **SYGET↔INJS LMD API**: `GET /api/interop/referentiel-injs`, SYGET `seances`,`etudiants-attendus`,`InteropPublier*`,`depublier`,`notifier-pointage`,... + INJS callbacks. **SYGET_INTEROP_API_TOKEN.** 
- **SYGET→Présences QR synchrone** `notifier-pointage` callback inbound + `etudiants-attendus` + `instantane`. 
- **PATCH SYGET** `PATCH /api/seances/<pk>` + `verifier_seance_modifiable` + `select_for_update`,`@transaction.atomic`,`empreinte`,`LectureInterop`,`SeanceVerrouillee`,`PATCH_ALLOWED`. 
- **No 2-phase commit distributed.** Local atomic + outbox + retry + `version` + `idempotency` + reconciliation. `NOTICE` reserved `CleOutboxDejaUtilisee`,`SelectionPublicationConcurrente`,`BarriereQuarantaineOutbox`,`PointageEnQuarantaine`,`CallbackEnQuarantaine`,`LectureInteropConflit`,`SeanceVerrouilleeError`,`empeinte`. 

### 5.2 Événementiel (reliable)

- **SYGET `SyncOutboxEvent`** in same DB txn as registry change. `event_uuid`,`idempotency_key=syget:<uuid>:v<version>:<EVENT>`,`event_type`,`seance_version`,`payload`,`PENDING/DELIVERED/FAILED`,`tentatives`,`next_retry`,`consomme_par_pull`,`delivered`. 
- **Pull** `GET /api/interop/evenements?apres=&non_consommes=1`, `POST evenements/<id>/acquitter`, `POST outbox/livrer`, `reprise/*`. **Push** HTTPS POST `X-Idempotency-Key`,`X-SYGET-Event-Type`,`X-SYGET-Signature sha256`, backoff `min(60,2**min(tentatives,5))`, no redirect, `SELECT FOR UPDATE`, `no outer transaction`, quarantaine. 
- **Outbox v1 inerte `INTEROP_REPRISE_*`**; `OutboxConsommateur.jeton_hash`,`OutboxLivraison`,`OutboxAnomalie`,`revendiquer`,`accuser`,`GenerationPerimee`,`QuarantaineOuverte`,`ConsommateurRefuse`,`retention`,`rejeu`,`prototype`. 
- **INJS LMD `SeanceEvenement`? GET INJS `gi_seance_evenement` + pull `apres`,`non_consommes`,`consomme`. Cible SYGET `SyncOutboxEvent`.** 
- **Présences QR events `notifier-pointage`,`CLOTUREE`,`etat_pointage`,`nb_pointages`,`statut`,`verrouillee`,`mise_en_quarantaine`,`resume_enregistre`,`outbox suspendue`,`quarantaine`,...** 
- **Ordering/revision: `seance_version`,`version`,`empreinte`,`idempotency_key`,`cle_logique`,`seance_uuid`,`event order not commit`, cursor `apres` may miss, `non replay order remote` SYGET doc -> Mission4 dedupe `event_uuid`,`idempotency_key`, revision `version`,`seance_version`,`processed`,`Guarantee at-least-once`, app idempotent.** 

---

## 6. SSO (renvoi doc 7 + faits)

**Existant** session Django + `RoleProtectedMixin` `ADMIN_EDT/DIRECTION_EDT/GESTIONNAIRE_EDT/RUP_EDT`,`PERM`,`scope`,`SYGET_INTEROP_API_TOKEN`,`hmac`,`_ControleCsrf`,`PRESENCES_QR_WEBHOOK`,`INJS_LMD_API_TOKEN`,`JWT Présences QR`,`authentication._has_role`,`IsEdt*`,`OPERATION_VIEW_ROLES`,`auth_db`,`seed_roles`,`is_staff`. **Pas OIDC vérifié.** **Cible OIDC** `SPECIFICATION_SSO_SYGET_INJS.md`. Service accounts `client_credentials`, `hmac`. 

---

## 7. Sécurité

- **Auth** OIDC SSO humains + `SYGET_INTEROP_API_TOKEN`,`INJS_LMD_API_TOKEN`,`PRESENCES_QR_WEBHOOK_SECRET`,`QR`,`HMAC`,`jeton_hash`, `service tokens`, `mTLS` recommandé. 
- **CSRF** session unsafe + `_ControleCsrfInterop`,`@csrf_exempt` recheck token,`CSRF_TRUSTED`, `SameSite`. 
- **RBAC + scope** `RoleProtectedMixin`,`shared.formations_scope`,`apps.injs_lmd.scope`,`exiger_seances_pour_session`,`registres_autorises`,`verrouiller_registre_session`,`photos_accessibles_session`,`exiger...`, `PRESENCES`, `INJS`, `ConsommateurRefuse`,`outbox global requires token/global`. 
- **Authz granular `seances.view_seance`,`change_seance`, `formations.view`,`change`, `simulation`, `parametrage`, `injs_lmd`, `PRESENCES_QR`,`INJS_LMD`,`ADMIN_EDT`,`DIRECTION`,`GESTIONNAIRE`,`RUP_EDT`.** 
- **Audit `PlanningAuditLog`,`PlanningRun`,`SeancePublicationRegistry`,`SyncOutboxEvent`,`OutboxAnomalie`,`NotificationPointageEnQuarantaine`,`ExternalEntityMapping`,`scolarite.JournalScolarite`,`presences.AuditLog`,``,`historique`,`snapshot`,`dernier_payload`,`version`,`publie_par`,`motif`,...** 
- **Idempotence, révisions, accusés, rejeu ``,`select_for_update`,`@transaction.atomic`,`CleOutbox`,`no outer`,`quarantaine`,`barriere`,`protected`,`verifier_seance_modifiable`,`PATCH`,`CSRF`,`JSON<=64`,`no injection`,`no secret`,`PII`,`backup`,`CSP`,`SRI`,`P0`,`...`.** 
- **No direct DB.** `P0` secrets `/livrables`,`auth_db`,`.venv`,`...` corrections Mission1 non appliquées; cible production `DJANGO_PRODUCTION`,`check--deploy`,`PG`,`backup`,`PITR`,`SECRET_KEY`,`ALLOWED`,`CSRF`,`SECURE_*`,`X_FRAME`,`no 500`,`...`. 

---

## 8. Déploiement

- **SYGET** `Dockerfile python:3.12-slim gunicorn config.wsgi 3 timeout600`, `DJANGO_PRODUCTION=1`, `POSTGRES_*`, `STATIC`,`migrate`,`collectstatic`,`seed`,`cron clearsessions`,`cron outbox livrer/reprise`, `...`. `deploy/recette`,`CI`,`PG16`. **Cible additif.** 
- **INJS LMD** `backend`, `frontend`, `PG`, `DRF`, `JWT`, `CORS`, `CURP`, `nginx`,... **no modif cible Mission3 doc.** 
- **Présences QR** `backend.presences`,`qr_badge_mobile`,`geofence`,`heartbeat`,`offline`,... 
- **Migration/bascule `Mission5`.** `edts_*`,`gi_*`,`Seance...`,`Campagne`,`...`,`historique`,`backup`,`restore`,`additif`,`read-only`,`no destruct`,`reconcilier`,`ExternalEntityMapping`,`SeancePublicationRegistry`,`SyncOutboxEvent`,``,`GET INJS off`,`no 2e`,`...`. 
- **Environnements dev/staging/prod isolés, `secrets` no commit, `SYGET`,`INJS`,`PRESENCES`,`QR`,`PG`,`STATIC`,`HSTS`,`proxy`,`TLS`,`...`.** 

---

## 9. Faits vs cible vs lacunes

| Aspect | Fait vérifié | Cible recommandée | Lacune |
|---|---|---|---|
| Maître referentiels | `apps.injs_lmd` miroirs + `ExternalEntityMapping` + `formations.referentiel_injs`,`scolarite`,`formations`,`...`,`apps.referentiels`,`apps.parametrage`,`apps.formations`,`apps.groupes`,`apps.auditeurs`,`apps.seances`,`apps.injs_lmd`,`...`,`no direct` | INJS LMD maître + SYGET API read + push events + mapping doc8 | `CM/TD/TP`,`Maquette`,`ECTS`,`LMD non pilotant`,`AnneeAcademiqueRef`,`...`,`NON CONFORME`,`NON VÉRIFIABLE`,`no 2PC`,`no exact`,`...` |
| SYGET EDT | `apps.seances`,`apps.simulation`,`apps.injs_lmd`,`SeancePublicationRegistry`,`SyncOutboxEvent`,``,`conflicts`,`apps.parametrage`,`apps.referentiels`,`apps.formations`,`apps.groupes`,`apps.auditeurs`,`apps...`,`Planning`,``,`apps.simulation` | unique EDT + `@verifier`,`conflits bloquants`,`C1-C10`,`Politique`,`reproductible`,`concurrence`,`...`,`Mission4` | `NON CONFORME`,``,`reprogrammer`,`salle_fixe`,`enseignant`,`...`,`apps.simulation`,`no CP-SAT`,`...`,`NON VÉRIFIABLE` |
| Présences QR | `apps.injs_lmd`,`PRESENCES_QR`,`notifier`,``,`Instantane`,`SalleProfil`,`formations.QRToken`,`presences`,`qr`,`Flutter`,`geofence`,`heartbeat`,`offline`,`rattrapage`,`...`,``,`AffectationCreneau`,`SessionModule`,`no Sync backend`,`gi`,`...` | `SYGET canonique`+`SyncOutboxEvent`+`notifier`+`ack`+`reprise`+`PRESENCES`; no direct DB | `NON VÉRIFIABLE` Présences QR prod; `no webhook backend GET`; `peut_ouvrir`; `QR_V2 non badgeables`; `formations.*`; `SessionModule`; `Mission4` |
| GET INJS | `edts`,`gi`,``,`Seance`,`Campagne`,``,`QR`,`Présences`,``,`formations.*`,`scolarite`,`...`,`no SSO`,`no Sync backend`,`v2`,`...` | remplacé SYGET; historique read-only; no 2e; migration `Mission5`. | `NON CONFORME doc`; `NON VÉRIFIABLE prod`; `gi`,`edts`,``,`...`,`peut_ouvrir`,`QR_V2`,`C1-C10`,``,`...`,`no DB target` |
| SSO | session + ``,`JWT Présences`,`IsEdt`,`OPERATION`,`hmac`,`service`,`...`,`no OIDC`,`auth_db`,`P0` | OIDC SSO `doc7`, roles, scope, disabled, logout, services | `NON CONFORME no-SSO`; `NON VÉRIFIABLE IdP`,`NON...` |
| Outbox | `SyncOutboxEvent`,``,`Outbox*`,`reprise inerte`,`Consommateur prototype`,`hmac`,`pull/push`,`acquitter`,`reprise`,``,`SeanceEvent gi`,`...`,`no 2PC`,`cursor not commit`,``,``,`no order remote` | `at-least-once`,`idempotency`,`version`,`ack`,`retry`,`rejeu`,`quarantaine`,`durable`,`...` | `NON CONFORME` ordering/distributed; `INTEROP_REPRISE` off; `ConsommateurOutboxPrototype`; `INJS_LMD_API_TOKEN`; `...`,`no...`,`NON VÉRIFIABLE`. |

---

## 10. Références doc6/7/8/9/10/11 + preuves

Doc6 `CONTRAT_API_SYGET_INJS_LMD` + `CONTRAT_API_SYGET_INJS_LMD.openapi.yaml`. Doc7 `SPECIFICATION_SSO`. Doc8 `MAPPING_REFERENTIELS`. Doc9 `SPECIFICATION_SYNCHRONISATION_SEANCES`. Doc10 `SPECIFICATION_INTEGRATION_PRESENCES_QR`. Doc11 `PLAN_MIGRATION`. Doc12 `PLAN_TESTS_E2E`. 

**SYGET `apps/injs_lmd/{models,api_views,services/sync_presences,services/injs_connector,services/reprise_outbox,scope,signals}.py`,`docs/openapi.yaml`,`docs/syget_injs_lmd`,`config/settings`,`shared`, `apps/seances`, `apps/simulation`, `apps.parametrage`,`apps.formations`,`apps.groupes`,`apps.auditeurs`,`apps.referentiels`,`apps.referentiels`,`apps.injs_lmd`,...`. GET `backend/edts`,`gi`,`presences`,`formations.*`,`scolarite.*`,`QRToken`,`...`. Présences `backend/presences`,`qr`. `AUDIT`,`MATRICE`,`INVENTAIRE`,`RAPPORT`.** 

*Fin ARCHITECTURE_INTEGRATION_SYGET_INJS_LMD.md — Mission 3 livrable 5.*
