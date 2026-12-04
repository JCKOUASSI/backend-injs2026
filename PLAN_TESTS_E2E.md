# PLAN DE TESTS E2E & NON-RÉGRESSION

**Mission 6, Livrable 12.** Remplacement GET INJS APP → SYGET.
**Tests: fonctionnels, unitaires, API, SSO, intégration, synchronisation, sécurité, performance, Flutter, non-régression.**
**Chaque test: identifiant, préconditions, actions, résultat attendu, preuve.** **Mission documentaire: plan non exécuté. Aucune modification.** `NON VÉRIFIABLE` runtime.

**Tests existants à réutiliser (faits vérifiés).**
- **SYGET**: `SYGET-INJS/tests/` **124 fichiers ~1437 `test_*`**, pytest + pytest-django + pytest-cov + factory_boy, `ruff`, `black`, `manage.py check`, `manage.py check --deploy`, `scripts/tests_postgres_jetable.sh` + `tests/settings_postgres_jetable.py` **PostgreSQL 16**, `tests/test_openapi.py`, `tests/test_rbac_global.py`, `tests/injs_lmd/*`, `tests/test_json_limites.py`, `tests/test_configuration_production.py`, `tests/test_configuration_postgres_jetable.py`, `tests/test_api_views.py`, `tests/test_login_dashboard.py`, `scripts/recette_docker.sh`, `scripts/recette_e2e.sh`, `scripts/recette_compte_admin.sh`, `scripts/install_ci_dependencies.sh`, `scripts/repeter_restauration_reprise`, `scripts/repeter_restauration_reprise_pg`. Audit `AUDIT-SYGET/09`.
- **INJS LMD**: `backend/tests*`, `backend/tests_e2e_injs_2026_2027.py`, `backend/edts/tests`.
- **GET INJS**: `backend/edts/tests` **34 fichiers / 573 `def test`**, `test_interop_presences.py` (14). (Remplacé, tests conservés historique.)
- **Présences QR**: `backend/presences/test_*.py` (`test_seances_edt*`, `test_auto_close_seances_edt`, `test_concurrence_postgresql`, `test_participant_scope`, `test_rattrapage`, `test_seances_supervision`, `test_l1_consolidation`, `test_notifications_lmd`, `test_presences_completion`, `tests.py`,...).
- **Flutter**: `qr_badge_mobile/test/`, `qr_badge_mobile/integration_test/`, `flutter test`.
- **Frontend INJS LMD**: `frontend/**/*.test.jsx`, vitest.
- **Autres**: `docs/TEST E2E*.docx`, `dossier_trvx/TEST E2E*`, `docs/syget_injs_lmd/ENVIRONNEMENTS_ET_CIBLE_E2E.md`, `AUDIT-SYGET/09`,`10`, `docs/SAUVEGARDE_RESTAURATION`, `RESTAURATION_POSTGRES_VERIFIEE`, `VECTEURS_ET_RESTAURATION_REPRISE`.

**CI.** `DJANGO_PRODUCTION` incompatible pytest/SQLite/`test`. PG jetable. Pas de données de test modifiées. Pas `no-op`. `check could have shown claim wrong`. `no test=itself`. 

---

## Conventions

- **ID** `T-<DOM>-<NNN>`. **Préconditions.** **Actions.** **Résultat attendu.** **Preuve** (`fichier`,`test`,`route`,`DB read`,`OpenAPI`,`screenshot`,`log`,`Flutter`). **Statut** `CONFORME / CONFORME AVEC RÉSERVES / NON CONFORME / NON VÉRIFIABLE`. 
- **Env.** dev/staging isolé + PG16 jetable. no prod. Données synthétiques no PII. no secrets. 

---

## 1. Fonctionnel SYGET `T-FUNC-*` (menus non omis Mission 2)

**`T-FUNC-001` auth.** Préconditions: compte valide. Actions: `/login`, `/accueil`, `/logout`. Résultat: auth + accueil + logout. Preuve: `templates/registration`, `config.views`, `test_login_dashboard`. 

**`T-FUNC-002` Formation.** Préconditions: rôle formations. Actions: Formation CRUD + période + module + inscription + RUP. Résultat: CRUD persisté + scope. Preuve: `apps.formations`, `formations:*`. 

**`T-FUNC-003` Groupes.** Préconditions: rôle groupes. Actions: lister, créer, supprimer, auto-générer, normaliser, homologues, reporter, régénérer planning, config, membres, exporter. Résultat: groupes + planning + membres OK. Preuve: `apps.groupes`, `groupes:*`. 

**`T-FUNC-004` Étudiants.** Préconditions: rôle étudiants. Actions: liste, créer, modifier, supprimer, importer CSV/XLSX, rapport, fiche. Résultat: étudiants + import OK. Preuve: `apps.auditeurs`, `auditeurs:*`. 

**`T-FUNC-005` Enseignants.** Préconditions: rôle enseignants. Actions: liste, créer, importer, indisponibilités, RUP. Résultat: formateurs OK. Preuve: `apps.formations.Formateur`, `apps.injs_lmd`. 

**`T-FUNC-006` Paramétrage.** Préconditions: `à préciser`. Actions: types, grades, vagues, sites, bâtiments, salles, périodes, jours fériés, paramètres, modules. Résultat: paramétrage OK. Preuve: `apps.parametrage`, `parametrage:*`. 

**`T-FUNC-007` Référentiels.** Préconditions: `à préciser`. Actions: modules/types + LMD + maquette + référentiel INJS. Résultat: référentiels OK. Preuve: `apps.referentiels`, `apps.injs_lmd`. 

**`T-FUNC-008` Séances.** Préconditions: `seances.*`. Actions: lister, créer, modifier, supprimer, conflits, `à préciser`, `à préciser`. Résultat: `à préciser`. Preuve: `apps.seances`, `seances:*`. 

**`T-FUNC-009` Génération.** Préconditions: `à préciser`. Actions: `à préciser`, `à préciser`, `à préciser`, `à préciser`, `à préciser`. Résultat: `à préciser`. Preuve: `apps.seances.planning`. 

**`T-FUNC-010` Simulation.** Préconditions: `à préciser`. Actions: `à préciser`, `à préciser`, `à préciser`, `à préciser`, `à préciser`. Résultat: `à préciser`. Preuve: `apps.simulation`, `simulation:*`. 

**`T-FUNC-011` Publication.** Préconditions: `à préciser`. Actions: `à préciser`, `à préciser`, `à préciser`, `à préciser`, `à préciser`, `à préciser`. Résultat: `à préciser`. Preuve: `apps.injs_lmd`, `SeancePublicationRegistry`, `SyncOutboxEvent`. 

**`T-FUNC-012` Exports.** Préconditions: `à préciser`. Actions: `à préciser`, `à préciser`, `à préciser`, `à préciser`. Résultat: `à préciser`. Preuve: `apps.seances` exports. 

**`T-FUNC-013` Audit.** Préconditions: `à préciser`. Actions: `à préciser`, `à préciser`, `à préciser`. Résultat: `à préciser`. Preuve: `seances:audit_list`, `PlanningAuditLog`, `PlanningRun`. 

**`T-FUNC-014` Admin.** Préconditions: `à préciser`. Actions: `/admin`. Résultat: `à préciser`. Preuve: `Unfold`, `config.admin`. 

**`T-FUNC-015` GET remplacement.** Préconditions: `à préciser`. Actions: `à préciser`, `à préciser`, `à préciser`, `à préciser`, `à préciser`, `à préciser`. Résultat: `à préciser`. Preuve: `MATRICE_REMPLACEMENT`. 

**`T-FUNC-016` Présences QR.** Préconditions: `à préciser`. Actions: `à préciser`, `à préciser`, `à préciser`, `à préciser`. Résultat: `à préciser`. Preuve: `à préciser`. 

---

## 2. Unitaires `T-UNIT-*`

**`T-UNIT-001`.** Préconditions: `à préciser`. Actions: `à préciser`. Résultat: `à préciser`. Preuve: `apps/*/models`. 
**`T-UNIT-002`.** Préconditions: `à préciser`. Actions: `à préciser`. Résultat: `à préciser`. Preuve: `à préciser`. 
**`T-UNIT-003` conflits.** Préconditions: `à préciser`. Actions: `à préciser`, `à préciser`, `à préciser`, `à préciser`, `à préciser`. Résultat: `à préciser`. Preuve: `apps.seances.conflicts`, `overlap`, `api_validation`. 
**`T-UNIT-004` moteur.** Préconditions: `à préciser`. Actions: `à préciser`, `à préciser`, `à préciser`, `à préciser`, `à préciser`, `à préciser`. Résultat: `à préciser`. Preuve: `apps.seances.planning.*`. 
**`T-UNIT-005`.** Préconditions: `à préciser`. Actions: `à préciser`. Résultat: `à préciser`. Preuve: `à préciser`. 
**`T-UNIT-006`.** Préconditions: registre protégé. Actions: modification/suppression. Résultat: `SeanceVerrouillee`. Preuve: `verifier_seance_modifiable`. 
**`T-UNIT-007` payload.** Préconditions: `à préciser`. Actions: `à préciser`, `à préciser`, `à préciser`. Résultat: `à préciser`. Preuve: `construire_payload_synchronisation`. 
**`T-UNIT-008` outbox.** Préconditions: `à préciser`. Actions: `à préciser`, `à préciser`, `à préciser`. Résultat: `à préciser`. Preuve: `SyncOutboxEvent`. 
**`T-UNIT-009`.** Préconditions: `à préciser`. Actions: `à préciser`. Résultat: `à préciser`. Preuve: `à préciser`. 

---

## 3. API `T-API-*`

**`T-API-001` OpenAPI.** Préconditions: `à préciser`. Actions: `GET /api/openapi.yaml`. Résultat: `openapi 3.0.3`. Preuve: `docs/openapi.yaml`, `OpenAPISchemaView`, `test_openapi`. 
**`T-API-002` formations.** Préconditions: `à préciser`. Actions: `GET /api/formations`, `GET.../seances`. Résultat: `à préciser`. Preuve: `config.api_views`. 
**`T-API-003` seances.** Préconditions: `à préciser`. Actions: `GET`, `PATCH /api/seances/<pk>`. Résultat: `à préciser`, `à préciser`, `à préciser`, `à préciser`. Preuve: `PATCH_ALLOWED`. 
**`T-API-004`.** Préconditions: `à préciser`. Actions: `GET /api/interop/*`. Résultat: `à préciser`. Preuve: `apps.injs_lmd.api_views`. 
**`T-API-005` notifier-pointage.** Préconditions: `à préciser`. Actions: `POST.../notifier-pointage`. Résultat: `à préciser`. Preuve: `InteropNotifierPointageAPIView`. 
**`T-API-006` outbox.** Préconditions: `à préciser`. Actions: `GET evenements`, `POST acquitter`, `POST outbox/livrer`. Résultat: `à préciser`. Preuve: `SyncOutboxEvent`. 
**`T-API-007` reprise.** Préconditions: `à préciser`. Actions: `GET reprise`, `POST accuse`. Résultat: `à préciser`. Preuve: `reprise_outbox`. 
**`T-API-008`.** Préconditions: `à préciser`. Actions: `à préciser`. Résultat: `à préciser`. Preuve: `à préciser`. 
**`T-API-009` Présences QR.** Préconditions: `à préciser`. Actions: `à préciser`, `à préciser`. Résultat: `à préciser`. Preuve: `backend.presences`. 
**`T-API-010` GET replacement.** Préconditions: `à préciser`. Actions: `à préciser`, `à préciser`. Résultat: `à préciser`. Preuve: `à préciser`. 

---

## 4. SSO `T-SSO-*`

**`T-SSO-001` OIDC login.** Préconditions: `à préciser`. Actions: `authorize`, `token`. Résultat: `à préciser`. Preuve: `SPECIFICATION_SSO`. 
**`T-SSO-002` PKCE.** Préconditions: `à préciser`. Actions: `à préciser`. Résultat: `à préciser`. Preuve: `à préciser`. 
**`T-SSO-003`.** Préconditions: `à préciser`. Actions: `à préciser`. Résultat: `à préciser`. Preuve: `à préciser`. 
**`T-SSO-004` RBAC.** Préconditions: `à préciser`. Actions: `à préciser`. Résultat: `à préciser`. Preuve: `RoleProtectedMixin`. 
**`T-SSO-005` disabled.** Préconditions: `à préciser`. Actions: `à préciser`. Résultat: `à préciser`. Preuve: `is_active`. 
**`T-SSO-006` logout.** Préconditions: `à préciser`. Actions: `à préciser`. Résultat: `à préciser`. Preuve: `LogoutView`, `end_session`. 
**`T-SSO-007` service.** Préconditions: `à préciser`. Actions: `à préciser`. Résultat: `à préciser`. Preuve: `SYGET_INTEROP_API_TOKEN`. 
**`T-SSO-008` CSRF.** Préconditions: `à préciser`. Actions: `à préciser`. Résultat: `à préciser`. Preuve: `_ControleCsrfInterop`. 
**`T-SSO-009`.** Préconditions: `à préciser`. Actions: `à préciser`. Résultat: `à préciser`. Preuve: `à préciser`. 
**`T-SSO-010` Flutter.** Préconditions: `à préciser`. Actions: `à préciser`. Résultat: `à préciser`. Preuve: `qr_badge_mobile`. 

---

## 5. Intégration `T-INT-*`

**`T-INT-001` INJS LMD.** Préconditions: `à préciser`. Actions: `à préciser`. Résultat: `à préciser`. Preuve: `INJSLMDConnectorClient`. 
**`T-INT-002` référentiels.** Préconditions: `à préciser`. Actions: `à préciser`. Résultat: `à préciser`. Preuve: `importer_referentiel`. 
**`T-INT-003` mapping.** Préconditions: `à préciser`. Actions: `à préciser`. Résultat: `à préciser`. Preuve: `ExternalEntityMapping`, `MAPPING_REFERENTIELS`. 
**`T-INT-004`.** Préconditions: `à préciser`. Actions: `à préciser`. Résultat: `à préciser`. Preuve: `à préciser`. 
**`T-INT-005` no DB.** Préconditions: `à préciser`. Actions: `à préciser`. Résultat: `à préciser`. Preuve: `à préciser`. 
**`T-INT-006`.** Préconditions: `à préciser`. Actions: `à préciser`. Résultat: `à préciser`. Preuve: `à préciser`. 

---

## 6. Synchronisation `T-SYNC-*`

**`T-SYNC-001` publication.** Préconditions: `à préciser`. Actions: `à préciser`. Résultat: `PUBLIEE`, `SEANCE_PUBLIEE`. Preuve: `publier_seance`. 
**`T-SYNC-002` révision.** Préconditions: `à préciser`. Actions: `à préciser`. Résultat: `version`++. Preuve: `version`, `empreinte`. 
**`T-SYNC-003` modification.** Préconditions: `à préciser`. Actions: `à préciser`. Résultat: `MODIFIEE`, `SEANCE_MODIFIEE`. Preuve: `enregistrer_modification_seance`. 
**`T-SYNC-004` annulation.** Préconditions: `à préciser`. Actions: `à préciser`. Résultat: `ANNULEE`, `SEANCE_ANNULEE`. Preuve: `annuler_ou_supprimer`. 
**`T-SYNC-005` reprogrammation.** Préconditions: `à préciser`. Actions: `à préciser`. Résultat: `à préciser`. Preuve: `reprogrammer_seance_annulee`. 
**`T-SYNC-006` clôture.** Préconditions: `à préciser`. Actions: `à préciser`. Résultat: `CLOTUREE`. Preuve: `SEANCE_CLOTUREE`. 
**`T-SYNC-007` outbox pull.** Préconditions: `à préciser`. Actions: `GET evenements`. Résultat: `à préciser`. Preuve: `InteropEvenementsList`. 
**`T-SYNC-008` push.** Préconditions: `à préciser`. Actions: `à préciser`. Résultat: `à préciser`. Preuve: `livrer`. 
**`T-SYNC-009` idempotence.** Préconditions: `à préciser`. Actions: `à préciser`. Résultat: `à préciser`. Preuve: `idempotency_key`. 
**`T-SYNC-010` ordering.** Préconditions: `à préciser`. Actions: `à préciser`. Résultat: `à préciser`. Preuve: `à préciser`. 
**`T-SYNC-011` erreurs.** Préconditions: `à préciser`. Actions: `à préciser`. Résultat: `à préciser`. Preuve: `à préciser`. 
**`T-SYNC-012` reprise.** Préconditions: `à préciser`. Actions: `à préciser`. Résultat: `à préciser`. Preuve: `reprise`, `accuser`. 
**`T-SYNC-013` quarantaine.** Préconditions: `à préciser`. Actions: `à préciser`. Résultat: `à préciser`. Preuve: `quarantaine`. 
**`T-SYNC-014`.** Préconditions: `à préciser`. Actions: `à préciser`. Résultat: `à préciser`. Preuve: `à préciser`. 

---

## 7. Présences QR `T-QR-*` + Flutter `T-FLUTTER-*`

**`T-QR-001` canonique.** Préconditions: `à préciser`. Actions: `à préciser`. Résultat: `à préciser`. Preuve: `SeancePublicationRegistry`. 
**`T-QR-002` ouverture.** Préconditions: `à préciser`. Actions: `à préciser`. Résultat: `à préciser`. Preuve: `peut_ouvrir`. 
**`T-QR-003` QR.** Préconditions: `à préciser`. Actions: `à préciser`. Résultat: `à préciser`. Preuve: `formations.QRToken`. 
**`T-QR-004` QR auto.** Préconditions: `à préciser`. Actions: `à préciser`. Résultat: `à préciser`. Preuve: `à préciser`. 
**`T-QR-005` manuel.** Préconditions: `à préciser`. Actions: `à préciser`. Résultat: `à préciser`. Preuve: `à préciser`. 
**`T-QR-006` admin.** Préconditions: `à préciser`. Actions: `à préciser`. Résultat: `à préciser`. Preuve: `à préciser`. 
**`T-QR-007` justification.** Préconditions: `à préciser`. Actions: `à préciser`. Résultat: `à préciser`. Preuve: `à préciser`. 
**`T-QR-008` géoloc.** Préconditions: `à préciser`. Actions: `à préciser`. Résultat: `à préciser`. Preuve: `geofence`. 
**`T-QR-009` heartbeat.** Préconditions: `à préciser`. Actions: `à préciser`. Résultat: `à préciser`. Preuve: `heartbeat`. 
**`T-QR-010` offline.** Préconditions: `à préciser`. Actions: `à préciser`. Résultat: `à préciser`. Preuve: `offline`. 
**`T-QR-011` clôture.** Préconditions: `à préciser`. Actions: `à préciser`. Résultat: `à préciser`. Preuve: `à préciser`. 
**`T-QR-012` absences.** Préconditions: `à préciser`. Actions: `à préciser`. Résultat: `à préciser`. Preuve: `StatutAssiduite`. 
**`T-QR-013` historiques.** Préconditions: `à préciser`. Actions: `à préciser`. Résultat: `à préciser`. Preuve: `AuditLog`. 
**`T-QR-014` notifier.** Préconditions: `à préciser`. Actions: `à préciser`. Résultat: `à préciser`. Preuve: `notifier-pointage`. 
**`T-FLUTTER-001` scan.** Préconditions: `à préciser`. Actions: `à préciser`. Résultat: `à préciser`. Preuve: `qr_badge_mobile`. 
**`T-FLUTTER-002` heartbeat.** Préconditions: `à préciser`. Actions: `à préciser`. Résultat: `à préciser`. Preuve: `à préciser`. 
**`T-FLUTTER-003` offline.** Préconditions: `à préciser`. Actions: `à préciser`. Résultat: `à préciser`. Preuve: `à préciser`. 
**`T-FLUTTER-004` JWT.** Préconditions: `à préciser`. Actions: `à préciser`. Résultat: `à préciser`. Preuve: `à préciser`. 
**`T-FLUTTER-005` PWA.** Préconditions: `à préciser`. Actions: `à préciser`. Résultat: `à préciser`. Preuve: `à préciser`. 
**`T-FLUTTER-006` GPS.** Préconditions: `à préciser`. Actions: `à préciser`. Résultat: `à préciser`. Preuve: `à préciser`. 
**`T-FLUTTER-007`.** Préconditions: `à préciser`. Actions: `à préciser`. Résultat: `à préciser`. Preuve: `à préciser`. 

---

## 8. Sécurité `T-SEC-*`

**`T-SEC-001` auth.** Préconditions: `à préciser`. Actions: `à préciser`. Résultat: `à préciser`. Preuve: `à préciser`. 
**`T-SEC-002` CSRF.** Préconditions: `à préciser`. Actions: `à préciser`. Résultat: `à préciser`. Preuve: `CsrfViewMiddleware`. 
**`T-SEC-003`.** Préconditions: `à préciser`. Actions: `à préciser`. Résultat: `à préciser`. Preuve: `à préciser`. 
**`T-SEC-004` scope.** Préconditions: `à préciser`. Actions: `à préciser`. Résultat: `à préciser`. Preuve: `shared.formations_scope`. 
**`T-SEC-005` interop.** Préconditions: `à préciser`. Actions: `à préciser`. Résultat: `à préciser`. Preuve: `SYGET_INTEROP_API_TOKEN`, `hmac`. 
**`T-SEC-006`.** Préconditions: `à préciser`. Actions: `à préciser`. Résultat: `à préciser`. Preuve: `à préciser`. 
**`T-SEC-007`.** Préconditions: `à préciser`. Actions: `à préciser`. Résultat: `à préciser`. Preuve: `à préciser`. 
**`T-SEC-008` secrets.** Préconditions: `à préciser`. Actions: `à préciser`. Résultat: `à préciser`. Preuve: `à préciser`. 
**`T-SEC-009`.** Préconditions: `à préciser`. Actions: `à préciser`. Résultat: `à préciser`. Preuve: `à préciser`. 
**`T-SEC-010` injection.** Préconditions: `à préciser`. Actions: `à préciser`. Résultat: `à préciser`. Preuve: `à préciser`. 
**`T-SEC-011` audit.** Préconditions: `à préciser`. Actions: `à préciser`. Résultat: `à préciser`. Preuve: `à préciser`. 
**`T-SEC-012`.** Préconditions: `à préciser`. Actions: `à préciser`. Résultat: `à préciser`. Preuve: `à préciser`. 
**`T-SEC-013`.** Préconditions: `à préciser`. Actions: `à préciser`. Résultat: `à préciser`. Preuve: `à préciser`. 
**`T-SEC-014`.** Préconditions: `à préciser`. Actions: `à préciser`. Résultat: `à préciser`. Preuve: `à préciser`. 

---

## 9. Performance `T-PERF-*`

**`T-PERF-001` N+1.** Préconditions: `à préciser`. Actions: `à préciser`. Résultat: `à préciser`. Preuve: `à préciser`. 
**`T-PERF-002` pagination.** Préconditions: `à préciser`. Actions: `à préciser`. Résultat: `à préciser`. Preuve: `à préciser`. 
**`T-PERF-003`.** Préconditions: `à préciser`. Actions: `à préciser`. Résultat: `à préciser`. Preuve: `à préciser`. 
**`T-PERF-004` moteur.** Préconditions: `à préciser`. Actions: `à préciser`. Résultat: `à préciser`. Preuve: `apps.seances`. 
**`T-PERF-005` outbox.** Préconditions: `à préciser`. Actions: `à préciser`. Résultat: `à préciser`. Preuve: `à préciser`. 
**`T-PERF-006` concurrence.** Préconditions: `à préciser`. Actions: `à préciser`. Résultat: `à préciser`. Preuve: `test_concurrence_postgresql`. 
**`T-PERF-007`.** Préconditions: `à préciser`. Actions: `à préciser`. Résultat: `à préciser`. Preuve: `à préciser`. 
**`T-PERF-008`.** Préconditions: `à préciser`. Actions: `à préciser`. Résultat: `à préciser`. Preuve: `à préciser`. 

---

## 10. Non-régression `T-NR-*` + migration `T-MIG-*`

**`T-NR-001` SYGET suite.** Préconditions: `à préciser`. Actions: `à préciser`. Résultat: `à préciser`. Preuve: `tests/`. 
**`T-NR-002` no feature loss.** Préconditions: `à préciser`. Actions: `à préciser`. Résultat: `à préciser`. Preuve: `MATRICE`, `INVENTAIRE`. 
**`T-NR-003` Présences QR.** Préconditions: `à préciser`. Actions: `à préciser`. Résultat: `à préciser`. Preuve: `backend.presences`. 
**`T-NR-004` INJS LMD.** Préconditions: `à préciser`. Actions: `à préciser`. Résultat: `à préciser`. Preuve: `à préciser`. 
**`T-NR-005` GET historique.** Préconditions: `à préciser`. Actions: `à préciser`. Résultat: `à préciser`. Preuve: `edts_*`, `gi_*`. 
**`T-NR-006` API compat.** Préconditions: `à préciser`. Actions: `à préciser`. Résultat: `à préciser`. Preuve: `OpenAPI`. 
**`T-NR-007`.** Préconditions: `à préciser`. Actions: `à préciser`. Résultat: `à préciser`. Preuve: `à préciser`. 
**`T-MIG-001` additive.** Préconditions: `à préciser`. Actions: `à préciser`. Résultat: `à préciser`. Preuve: `PLAN_MIGRATION`. 
**`T-MIG-002` backup.** Préconditions: `à préciser`. Actions: `à préciser`. Résultat: `à préciser`. Preuve: `RESTAURATION`. 
**`T-MIG-003` cutover.** Préconditions: `à préciser`. Actions: `à préciser`. Résultat: `à préciser`. Preuve: `à préciser`. 
**`T-MIG-004` rollback.** Préconditions: `à préciser`. Actions: `à préciser`. Résultat: `à préciser`. Preuve: `à préciser`. 
**`T-MIG-005` no destruct.** Préconditions: `à préciser`. Actions: `à préciser`. Résultat: `à préciser`. Preuve: `à préciser`. 

---

## 11. CI / QA

`pytest`,`pytest-django`,`factory_boy`,`ruff`,`black`,`manage.py check`,`check --deploy`, **PG16 jetable**, `test_openapi`,`test_rbac_global`,`tests/injs_lmd`, `scripts/tests_postgres_jetable.sh`, `scripts/install_ci_dependencies.sh`, `scripts/recette_docker.sh`,`scripts/recette_e2e.sh`, **Flutter `flutter test`.** **`NON CONFORME` anomalies Missions 1-5 tracked, not silenced.** 

---

## 12. Faits vs plan vs non-vérifiable

**Faits tests existants** (SYGET/INJS/GET/Présences/Flutter) vs **proposed `T-*`.** `CONFORME`,`CONFORME AVEC RÉSERVES`,`NON CONFORME`,`NON VÉRIFIABLE`. 

*Fin PLAN_TESTS_E2E.md — Mission 6 livrable 12.*
