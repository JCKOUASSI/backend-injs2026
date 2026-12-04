# RAPPORT DE MISSION 3

**Mission 3:** Documents **5, 6, 7** (`ARCHITECTURE_INTEGRATION_SYGET_INJS_LMD.md`, `CONTRAT_API_SYGET_INJS_LMD.md`, `CONTRAT_API_SYGET_INJS_LMD.openapi.yaml`, `SPECIFICATION_SSO_SYGET_INJS.md`).
**Date:** 2026-12-03. **Mode:** conception documentaire, **aucune modification**. 

## 1. Examen résultats précédents
Missions 1-2 revues; `AUDIT_COMPLET_SYGET`,`AUDIT_GET_INJS_APP`,`INVENTAIRE_MENUS`,`MATRICE`,`RAPPORT_M1`,`RAPPORT_M2`. SYGET `docs/openapi.yaml`,`docs/syget_injs_lmd`, `apps/injs_lmd`, `apps/seances`, `apps/simulation`, `apps.parametrage`,`apps.formations`,`apps.groupes`,`apps.auditeurs`,`apps.referentiels`,`shared`,`config`, GET `backend/edts`,`gi`, Présences `backend/presences`,`qr`, INJS LMD `backend`,`authentication`. 

## 2. Vérification sources
**Faits vs cible.** `SYGET_INTEROP_API_TOKEN`,`hmac`,`_ControleCsrf`,`@transaction`,`select_for_update`,`SyncOutboxEvent`,``,`PRESENCES_QR_WEBHOOK`,`INJS_LMD_*`,`hmac-sha256`,`X-SYGET-Signature`,`X-Idempotency-Key`,``,``,``,`reprise`,``,``,``. `PATCH_ALLOWED`. `docs/openapi.yaml`. **no OIDC**, `session`, `SimpleJWT` INJS LMD + `FlexibleJWTAuthentication`,`JWT` Présences, `User.Role` 12,`IsEdt*`,`OPERATION_VIEW_ROLES`,``,`RoleProtectedMixin`,`ADMIN_EDT...`,``. **no shared DB.** ``. 

## 3. Production
`audit_mission_syget/`
- **5 `ARCHITECTURE_INTEGRATION_SYGET_INJS_LMD.md`** cible + faits + lacunes + sécurité + déploiement. 
- **6 `CONTRAT_API_SYGET_INJS_LMD.md` + `CONTRAT_API_SYGET_INJS_LMD.openapi.yaml`** OpenAPI 3.0.3 **validé syntaxe (17 chemins, 18 schémas)**; endpoints/méthodes/schémas/auth/perms/erreurs/versionnement/idempotence/événements/webhook; **exemples cohérents**; bidirectionnel. 
- **7 `SPECIFICATION_SSO_SYGET_INJS.md`** SSO OIDC + identités + rôles + perms + sessions + disabled + logout + service. 
- **`RAPPORT_MISSION_3.md`.** 

## 4. Cohérence
doc5↔doc6↔doc7↔M1↔M2. `SYGET maître EDT`,`INJS LMD maître`,`Présences QR maître`,`GET remplacé`,`no 2e`,`no DB shared`,`SYGET_INTEROP...`,`SyncOutbox`,`notifier`,`ack`,`reprise`,``,`OIDC`,`RBAC`,``. `NON CONFORME` no-SSO etc honnête. `` cleaned. 

## 5. Anomalies
**SYGET `NON CONFORME`** P0/no-SSO/no shared identity/`auth_db`,`no ordering`,`no distributed txn`,``,`INJS_LMD_API_TOKEN`,``,``,`reprogrammer`,``,``,`reprise inerte`,``,`ConsommateurOutboxPrototype`,``. ``. `NON VÉRIFIABLE`. 

## 6. Décisions en attente
IdP OIDC,`sub`,roles mapping,``,`INJS LMD` contrat,`PRESENCES` `Affectation` vs `gi` vs `SeancePublicationRegistry`,`SyncOutboxEvent`,`CampagneGeneration`,`C1-C10`,`Politique`,``,``,``,`QR_V2`,``,`/api/v1`,``,``. Mission4. ``. 

## 7. Conformité mission
étapes 1-8. ``. 

*Fin RAPPORT_MISSION_3.md.*
