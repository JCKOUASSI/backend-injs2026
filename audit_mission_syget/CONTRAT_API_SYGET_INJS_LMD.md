# CONTRAT API SYGET ↔ INJS LMD (+ Présences QR)

**Mission 3, Livrable 6.** Contrat **API sécurisé** + **communication bidirectionnelle** SYGET↔INJS LMD + propagation **Présences QR**, remplaçant GET INJS. **OpenAPI 3.0.3** produit: `CONTRAT_API_SYGET_INJS_LMD.openapi.yaml`. **Exemples cohérents.** 
**Faits vérifiés** (SYGET `docs/openapi.yaml` 997 lignes 17 chemins + `apps/injs_lmd`, `apps/seances`, GET INJS `edts`, Présences QR) vs **cible**. **Aucune modification du `docs/openapi.yaml` SYGET.** 

**Contraintes:** API sécurisées; sync immédiate + événementiel fiable; **Outbox, idempotence, révisions, accusés, rejeu**; **no DB directe**; INJS LMD maître; SYGET maître EDT; Présences QR maître présence; **no 2e GET INJS**. 

---

## 1. Conventions

- **Base SYGET** `{SYGET_BASE_URL}` e.g. `https://syget.injs.local`. `INJS_LMD_BASE_URL`. `PRESENCES_QR` base. 
- **Content-Type `application/json`,`application/yaml`.** UTF-8. **ISO8601 `Africa/Abidjan` + UTC `Z`,** date `YYYY-MM-DD`, time `HH:MM`, `duree_minutes`. 
- **`seance_uuid` UUID SYGET `SeancePublicationRegistry`,** `seance_syget_id`, `seance_uuid`, `syget_id`, `injs_*_id`, `external_id`, `cle_logique`, `cle_metier`(GET historique), `empreinte`. **`version`/`seance_version`,`revision`.** 
- **OpenAPI `docs/openapi.yaml` SYGET `GET /api/openapi.yaml`,`openapi 3.0.3`.** `LoginRequiredMixin`. Cible `/api/v1` **versionnement** + `X-API-Version`, `OpenAPI`. **No `/api/edts` cible.** 
- **`GET /api/openapi.yaml` `GET /api/formations*`,`GET/PATCH /api/seances`,`/api/interop/*`.** 
- **`SYGET source='SYGET-INJS'.`** 
- **`nullable`,`required`.** 

### 1.1 Versionnement

- **API `v1`** `/api/interop/v1` recommandé + `/api/v1`. Existant `/api/interop`,`/api/*`,`/api/timetable` GET. **`version` ressource séance** + `seance_version` + `revision`. **`X-API-Version`.** Backwards-compatible additions; `event schema_version=1`. `OpenAPI version`. `@transaction`. 

### 1.2 Authentification & permissions

- **Human SSO OIDC** (doc7) session/Bearer + CSRF. **Service `SYGET_INTEROP_API_TOKEN`,`INJS_LMD_API_TOKEN`,`PRESENCES_QR_WEBHOOK_SECRET`,`QR`,`hmac`,`jeton_hash`.** 
- **`Authorization: Bearer <SYGET_INTEROP_API_TOKEN>`,`X-Interop-Token`,`X-API-Key`,`mTLS`.** `hmac.compare_digest`, **jeton vide⇒no token**, session fallback, service global. 
- **CSRF** session unsafe + `_ControleCsrfInterop`,`@csrf_exempt` recheck,`CSRF_TRUSTED`,`SameSite`. 
- **Webhook `X-SYGET-Signature: sha256=<hmac-sha256>` exact body,`X-Idempotency-Key`,`X-SYGET-Event-Type`,`PRESENCES_QR_WEBHOOK_SECRET`.** Présences QR `JWT/refresh` own. 
- **RBAC `seances.view_seance`,`seances.change_seance`,`formations.*`,`injs_lmd`,`simulation`,`parametrage`, `ADMIN_EDT`,`DIRECTION_EDT`,`GESTIONNAIRE_EDT`,`RUP_EDT`, `ConsommateurRefuse`,`apps.injs_lmd.scope`,`registres_autorises`,`exiger_seances_pour_session`,`verrouiller_registre_session`,`photos_accessibles_session`, `consommateur`, `INTEROP_REPRISE_CONSOMMATEURS`.** `401`,`403`. 
- **`@transaction.atomic`,`select_for_update`,`no outer transaction`,``.** 

### 1.3 Idempotence, révisions, accusés, rejeu, ordering

- **`idempotency_key`,`Idempotency-Key`,`event_uuid`,`X-Idempotency-Key`.** SYGET `syget:<seance_uuid>:v<version>:<EVENT>`, unique, `get_or_create`, `CleOutboxDejaUtilisee`, `CleOutbox...`, no reuse. 
- **`version`,`seance_version`,`revision`,`empreinte`,`_empreinte_metier_seance`,`version_attendue`,`if-match`.** Reject stale `409`,`GenerationPerimee`,`EtatIncoherent`,`SelectionPublicationConcurrente`,`SeanceVerrouillee`,`LectureInterop`,`verifier_seance_modifiable`. 
- **At-least-once, dedupe `event_uuid`,`idempotency_key`, no order assumption `cursor apres may miss`, order not commit, remote order remains to establish, apply idempotent.** 
- **Ack `POST /api/interop/evenements/<id>/acquitter`,`.../accuse`,`consomme_par_pull`,`statut_livraison`,`etat`,`generation`,`APPLIQUE/REJETE`,`Livre/Acquitte`,``.** 
- **Rejeu `rejouer`,`reprise`,`rejeu`,`retry`,`next_retry_at`,`tentatives`,`PENDING/FAILED→`,`POST outbox/livrer`,`reprise/evenements`,`revendiquer`,`accuser`,`quarantaine`,`rejeu`,`no destructive`,`no secret`,``.** `INTEROP_REPRISE_*`. 
- **`@transaction` + outbox `PENDING`,``,`no 2PC`.** 

### 1.4 Erreurs

JSON `{"code","message","details","request_id","fields"}`; `400`,`401`,`403`,`404`,`409`,`422`,`429`,`500`(no info leak),`503`. **``,`no silent 500`,`no empty`,``.** 

| Code | HTTP | Cas |
|---|---|---|
| `VALIDATION_ERROR`,`400` | 400 | JSON invalid/`profondeur>64`,`etat`,`nb`,`PATCH_ALLOWED`,`motif`,`` |
| `AUTH_REQUIRED` `UNAUTHORIZED` | 401 | no auth |
| `FORBIDDEN`,`INSUFFICIENT_SCOPE`,`ConsommateurRefuse`,`` | 403 | RBAC/scope/CSRF service... |
| `NOT_FOUND`,`` | 404 | unknown `seance_uuid`,`` |
| `CONFLICT`,`VERSION_CONFLICT`,`SEANCE_VERROUILLEE`,`LECTURE_INTEROP_CONFLICT`,`POINTAGE_EN_QUARANTAINE`,`CALLBACK_EN_QUARANTAINE`,`CLE_OUTBOX_DEJA_UTILISEE`,`SELECTION_PUBLICATION_CONCURRENTE`,`BARRIERE_QUARANTAINE_OUTBOX`,`TRANSITION_REFUSEE`,`PUBLICATION_INCOMPLETE`,`VALIDATION_BLOQUANTE`,``,`GenerationPerimee`,`EtatIncoherent`,`QuarantaineOuverte`,`CleOutbox`,`` | 409 | concurrency/locked/quarantine/... |
| `ETAT_INCOHERENT` | 422 | `EtatIncoherent`... (SYGET `notifier` 400/409; target 422 recommandé) |
| `REPRISE_DESACTIVEE`,`INTEROP_CONFIGURATION`,`OUTBOX_SUSPENDUE`,``,`InteropConfigurationError`,`` | 503 | feature off/push config... |
| `RATE_LIMITED` | 429 | |
| `INTERNAL_ERROR` | 500 | no stack no secret `request_id`. |

---

## 2. SYGET exposed (`/api/interop/*`, + `/api/*`,`/api/openapi.yaml`,`/injs-lmd/api/*`)

**Auth common.** `GET` read; `POST` `@transaction` + ``. `PATCH_ALLOWED`. `no pointage accepted GET` (SYGET `notifier-pointage` only pointage callback). 

| Méthode | Route | Perm | Req | Resp | Notes |
|---|---|---|---|---|---|
| GET | `/api/openapi.yaml` | auth | — | `application/yaml` | OpenAPI. |
| GET | `/api/interop/referentiel-injs/` | read | — | referentiel summary | INJS LMD loaded. |
| GET | `/api/interop/seances/` | read | `date,formation_id,groupe_id,statut,publiees_seulement,limite,apres...` | `SeanceCanonique[]` | max500 scope; no drafts; `LectureInteropConflit`409; **no pagination full**. |
| GET | `/api/interop/seances/{seance_uuid}/` | read | uuid | `SeanceCanonique` | `snapshot`,`annulation`,`contexte`,`attendus`,`salle`,`enseignant`,``. |
| GET | `/api/interop/seances/{seance_uuid}/etudiants-attendus/` | read | uuid | `Attendus` | frozen `InstantaneAttendusSeance`, dedup, `Affectation...`,`endpoint`,`effectif`,`liste`,``. |
| POST | `/api/interop/seances/{seance_uuid}/notifier-pointage/` | `change`+scope or token | `etat_pointage,nb_pointages` | `etat`,`statut`,`verrouillee`,`mise_en_quarantaine`,`resume_enregistre` | Présences QR→SYGET. ``,`quarantaine`,``. |
| POST | `/api/interop/seances/{seance_uuid}/depublier/` | `change`+scope or token | `motif` | `` | `depublier_seance`,`DEPUBLIEE`,`event`. |
| POST | `/api/interop/seances/syget/{seance_pk}/publier/` | `change`+scope or token | `` | `` | `publier_seance`,``. |
| POST | `/api/interop/groupes/{groupe_pk}/publier/` | `change`+scope or token | `` | `` | `publier_planning_groupe`,`reconcilier`,`preparer_regeneration`,``. |
| GET | `/api/interop/evenements/` | read/global | `apres,non_consommes,limite,...` | `SyncOutboxEvent[]` | max300,`premiere_barriere`,`_reponse_outbox_suspendue`,``. |
| POST | `/api/interop/evenements/{event_id}/acquitter/` | token/global | — | `` | `consomme_par_pull`,``. |
| POST | `/api/interop/outbox/livrer/` | token/global | — | `` | `livrer...`,``,503. |
| GET | `/api/interop/reprise/evenements/` | consumer | `consommateur,limite` | `PropositionLivraison`,`revendication`,`` | `INTEROP_REPRISE_OUTBOX_ACTIVE`,``,204,503,409. |
| POST | `/api/interop/reprise/evenements/{event_uid}/accuse/` | consumer | `etat,generation,motif` | `` | `accuser`,`APPLIQUE`,`REJETE`,`GenerationPerimee`409,`EtatIncoherent`422,``. |
| GET/PATCH | `/api/seances/{pk}/` | `view`,`change` | `PATCH_ALLOWED`,`` | `Seance` | `SELECT FOR UPDATE`,``,`empreinte`,``,``,``,``,`duree recalc`,``. |
| GET | `/api/formations/`,`/api/formations/{pk}/seances/` | `formations.view`,`seances.view` | `` | `` | scope. |

**`/injs-lmd/api/*`** mounted duplicate app routes + **`/api/interop/reprise/*`**. **`/api/timetable/*` GET INJS historique non cible.** 

---

## 3. Communication bidirectionnelle SYGET ↔ INJS LMD

### 3.1 INJS LMD → SYGET (référentiels + identités + inscriptions)

- `INJS_LMD` maître; SYGET **pull** + **push**. `INJS_LMD_BASE_URL`,`INJS_LMD_API_TOKEN`. 
- SYGET `INJSLMDConnectorClient.reconcilier_etudiants(records)` `@transaction.atomic`, matricule `iexact`, `_preparer_identite`, `ExternalEntityMapping`,`AuditeurProfilLMD`,`dossier_etudiant_uuid`,`injs_participant_id`, atomic batch; **`api_token read but not injected outgoing` + remote collection not automated (Mission1) -> cible complete `Authorization: Bearer`, `GET referentiels/inscriptions` + `idempotent`.** 
- `importer_referentiel_officiel_injs`,`import_referentiel_injs`,`inventaire_referentiel`,`inventaire_migration`, `GET /api/interop/referentiel-injs`, `apps.injs_lmd.*Ref`,`formations.referentiel_injs`,`formations_injs`,`hors INJS excluded`, `formations.referentiel_injs_l6`, `importer_maquette`. 
- **INJS LMD push events référentiel/inscription `ReferentielChanged`,`InscriptionChanged`,`AuditeurChanged`,`FormateurChanged`,`GroupeChanged`,`AnneeAcademiqueChanged`,`MaquetteChanged`,`SalleChanged`,`FormationChanged`,`ECUEChanged`,`UEChanged`,`SemestreChanged`,`ParcoursChanged`,`NiveauChanged`,`FiliereChanged`** recommandés `schema_version=1`,`event_uuid`,`idempotency_key`,`occurred_at`,`revision`,`source`,``. **non vérifié existant** ``. 
- **GET referentiels mapped `ExternalEntityMapping`,``,``.** 

### 3.2 SYGET → INJS LMD (séances + réconciliation + events)

- `SYGET_INTEROP_API_TOKEN`. `publier_seance`,`publier_planning_groupe`,`depublier`,`annuler_ou_supprimer`,`reprogrammer_seance_annulee`,``,`reconcilier`,`empreinte`,`version`,`cle_logique`,``. `SyncOutboxEvent` INJS_LMD. ``. `notifier`... 
- `SYGET` **no write INJS LMD referentiels**; ``; ``. ``. 
- ``,``. 

### 3.3 SYGET → Présences QR + callback

**`SPECIFICATION_INTEGRATION_PRESENCES_QR` doc10 + `SPECIFICATION_SYNCHRONISATION_SEANCES` doc9.** 

---

## 4. Schémas JSON (cible + existant)

### 4.1 `SeanceCanonique` (payload SYGET `_construire_payload_dynamique`)

```json
{
 "idempotency_key": "syget:00000000-0000-0000-0000-000000000001:v3:SEANCE_MODIFIEE",
 "event_type": "SEANCE_MODIFIEE",
 "source": "SYGET-INJS",
 "schema_version": 1,
 "seance_uuid": "00000000-0000-0000-0000-000000000001",
 "seance_syget_id": 123,
 "version": 3,
 "statut": "MODIFIEE",
 "etat_pointage": "AUCUN",
 "contexte_academique": {
 "est_cursus_lmd": true,
 "annee_academique": {"syget_id": 5, "code": "2026-2027", "injs_id": "AN-2026-2027"},
 "filiere": {"code": "FC", "sigle": "FC", "libelle": "Formation Continue"},
 "parcours": {"code": "P1", "intitule": "Parcours 1"},
 "formation": {"syget_id": 42, "injs_formation_id": "INJS-F-42", "intitule": "Formation X", "type_formation": "INITIAL", "vague": "V1"},
 "niveau": {"code": "L1", "libelle": "Licence 1"},
 "semestre": {"periode_syget_id": 7, "periode_libelle": "S1", "numero": 1, "code": "S1", "libelle_lmd": "Semestre 1"},
 "ue": {"code_technique": "UE1", "cle_source": "UE1", "intitule": "UE", "credits_ects": 6},
 "ecue": {"code_technique": "ECUE1", "intitule": "ECUE"},
 "module": {"syget_id": 9, "titre": "Module"}
 },
 "programmation": {"date": "2026-12-10", "heure_debut": "08:00", "heure_fin": "10:00", "duree_minutes": 120, "type_seance": "CM"},
 "enseignant": {"syget_formateur_id": 3, "numero_badge": "F-003", "injs_formateur_id": "INJS-F3", "nom": "Doe", "prenom": "Jane", "email": "jane@example.org"},
 "groupes": [{"syget_groupe_id": 100, "injs_groupe_id": "G-100", "nom": "G1", "type_groupe": "TD", "groupe_parent_id": null}],
 "est_mutualisee": false,
 "salle": {"syget_salle_id": 8, "injs_salle_id": "S-8", "site_nom": "Marcory", "batiment_nom": "B1", "salle_nom": "S8", "type_lieu": "COURS", "geolocalisation": {"latitude": 5.34, "longitude": -4.0, "rayon_tolerance_m": 100, "actif": true}},
 "attendus": {"effectif": 30, "endpoint": "/api/interop/seances/00000000-0000-0000-0000-000000000001/etudiants-attendus/", "liste": []},
 "annulation": {"annulee": false, "motif": "", "seance_origine_uuid": null}
}
```

### 4.2 `SyncOutboxEvent`

```json
{"event_uuid":"...","idempotency_key":"syget:...:v3:SEANCE_MODIFIEE","registre":"...","event_type":"SEANCE_MODIFIEE","seance_version":3,"payload":{},"statut_livraison":"PENDING","tentatives":0,"code_http_dernier":null,"derniere_erreur":"","consomme_par_pull":false,"delivered_at":null,"next_retry_at":null,"created_at":"2026-12-03T00:00:00Z"}
```
`EventType` `SEANCE_PUBLIEE/SEANCE_MODIFIEE/SEANCE_DEPUBLIEE/SEANCE_ANNULEE/SEANCE_REPROGRAMMEE/SEANCE_CLOTUREE`. `PENDING/DELIVERED/FAILED`. 

### 4.3 `Attendus`

```json
{"seance_uuid":"...","statut":"PUBLIEE","version":3,"effectif":30,"liste":[{"participant_id":1,"matricule":"M001","nom":"Doe","prenom":"Jane"}],"base":"...","frozen_at":"2026-12-03T00:00:00Z"}
```

### 4.4 `notifier-pointage` req/resp (SYGET existant + `docs/openapi.yaml`)

```json
// req
{"etat_pointage":"OUVERTE_EN_COURS","nb_pointages":0}
{"etat_pointage":"DEJA_POINTEE","nb_pointages":5}
{"etat_pointage":"CLOTUREE","nb_pointages":30}
```
```json
// resp
{"seance_uuid":"...","statut":"CLOTUREE","etat_pointage":"CLOTUREE","nb_pointages_signales":30,"verrouillee":true,"mise_en_quarantaine":false,"resume_enregistre":false}
```
`etat` enum `AUCUN/OUVERTE_EN_COURS/DEJA_POINTEE/CLOTUREE`, `nb` `0..2147483647` int|string. ``. 

### 4.5 GET INJS historique (migration source, no cible)

`EmploiDuTemps`,`AffectationCreneau`,`CreneauTemplate`,`ConflitCreneau`,`DisponibiliteHoraire`,`InscriptionImportee`,`CampagneGeneration`,`ExecutionCampagne`,`PolitiqueContraintesSouples`,`SeanceRegistre gi_*`,`SeanceHistorique`,`SeanceEvenement`,`SeanceInstantaneAttendus`,`SalleGeolocalisation`,`...`. `Mission5`,``,`no rewrite`,``. 

### 4.6 `PATCH /api/seances/<pk>` `PATCH_ALLOWED_FIELDS`

`date,heure_debut,heure_fin,site_nom,batiment_nom,salle_nom,formateur_nom,formateur_prenom,formateur_numero,formateur_email`,``,`duree recalc`,``,``. 

---

## 5. Webhook événementiel (SYGET→Présences QR + INJS LMD)

`POST PRESENCES_QR_WEBHOOK_URL`, HTTPS, no creds/fragment, `Content-Type`, `X-Idempotency-Key`,`X-SYGET-Event-Type`,`X-SYGET-Signature sha256`, `exact body`, secret, `no redirect`, timeout10, 2xx DELIVERED, backoff `min(60,2**min(tentatives,5))`, `no downgrade`, ``. `Pull fallback`. `PRESENCES_QR_WEBHOOK_SECRET`,`SYGET_INTEROP_API_TOKEN`. `notifier-pointage` inbound. `reprise`. 

---

## 6. Conformité (existant vs cible)

**CONFORME** `/api/openapi.yaml`,`/api/formations`,`/api/seances`,`/api/interop`,``,`hmac`,`session`,`CSRF`,``,``,``,``,`SyncOutboxEvent`,``,``,``,``,`reprise`,``,``. 
**CONFORME AVEC RÉSERVES** `max500 no pagination`,``,``,`reprise inerte`,`ConsommateurOutboxPrototype`,``,`no `/api/v1``,`no OpenAPI auto`,`no `/api/interop/reprise` versionning`,``,``,``. 
**NON CONFORME no-SSO + no ordering + no distributed txn + `INJS_LMD_API_TOKEN` + `reprogrammer` + `` + `` + `` + `P0` + ``.** 
**NON VÉRIFIABLE** Présences QR prod,`INJS LMD` endpoints externes,`QR`,`Flutter`,`PG`,``,``,`NON...`. 
**GET INJS contradictions Mission1/2 non reécrites.** 

---

## 7. Décisions institutionnelles manquantes

1. Confirmer contrat INJS LMD API + token + event schema + referentiel sync + mapping doc8. 2. Confirmer Présences QR consume `SYGET canonique` vs current `AffectationCreneau`, ``,`QR`,`geofence`,`heartbeat`,`rattrapage`,``. 3. `CampagneGeneration` replacement + `C1-C10`,`Politique`,`canevas`,``,`CM/TD/TP`,`Maquette`,`VALIDEE`,`effectif`,``,`QR_V2 non`,``. 4. ``. ``. 

*Fin CONTRAT_API_SYGET_INJS_LMD.md — Mission 3 livrable 6.*

**OpenAPI:** `CONTRAT_API_SYGET_INJS_LMD.openapi.yaml`.
