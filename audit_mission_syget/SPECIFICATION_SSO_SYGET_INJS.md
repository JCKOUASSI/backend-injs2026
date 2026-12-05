# SPÉCIFICATION SSO SYGET-INJS

**Mission 3, Livrable 7.** Authentification unique (SSO), identités, rôles, permissions, sessions, comptes désactivés, déconnexion, **étude OIDC**. **SYGET ↔ INJS LMD ↔ Présences QR (+ Flutter)** + services. 
**Faits vérifiés** vs **cible recommandée**. **Aucune modification.** 

---

## 1. État actuel (faits vérifiés) — pas de SSO opérationnel

- **SYGET-INJS**: `django.contrib.auth`, **session Django**, `LoginView/LogoutView`, `CsrfViewMiddleware`, `RoleProtectedMixin`, `LoginRequiredMixin`, `PermissionRequiredMixin`, **`ADMIN_EDT/DIRECTION_EDT/GESTIONNAIRE_EDT/RUP_EDT`**, superuser,`is_staff`, `seed_roles`, `creer_compte_demo`, **`auth_db` admin/admin P0**, `AUTH_PASSWORD_VALIDATORS`, `SESSION_COOKIE_*`, `CSRF_*`, `SameSite`, `DJANGO_IFRAME_COOKIES`, `PartitionedIframeCookiesMiddleware`, `DJANGO_ALLOW_IFRAME`, `scope`, `PERM`. **Pas `allauth`/`oidc`/`saml`/`oauth`** (`requirements.txt`, `config/settings`,grep). **service `SYGET_INTEROP_API_TOKEN`, `hmac`, `_ControleCsrf`, `PRESENCES_QR_WEBHOOK`, `INJS_LMD_API_TOKEN`, `OutboxConsommateur.jeton_hash`, `INTEROP_REPRISE`.** 
- **INJS LMD `backend`**: `authentication`, **`rest_framework_simplejwt` `FlexibleJWTAuthentication`** (`Bearer`, `X-JWT-Access`, `?access_token`,**`X-JWT-Access`+query only non-prod**,prod Bearer), **JWT+refresh**, `auth_classes`, `capabilities`, `role_groups`, `connexion_sure`, `profile_sync`, `badge_accounts`, `throttles`, `email`, `protected`, `rest_framework`, `CORS`, `django-cors-headers`, **`User.Role` 12** (`ADMIN,DIRECTION,CHEF_INJS_ADMIN,INJS_ADMIN,CHEF_SECRETARIAT,SECRETARIAT,FINANCE,ARCHIVE,ENCADRANT,SUPERVISEUR,FORMATEUR,AUDITEUR`, historical CPFAE no longer persisted, CHECK `auth.0024`), `_has_role`, `IsDFRC→ADMIN,INJS_ADMIN,CHEF_INJS_ADMIN`, `IsEdt*`, `OPERATION_VIEW_ROLES`, `CURP`, `ProtectedRoute`, `capacite`, `module`, `action`. **Pas `allauth` OIDC vérifié; SimpleJWT≠OIDC.** 
- **Présences QR**: `backend.presences`, **JWT+refresh own**, `badge accounts`, `Flexible...`, `formations.*`, `authentication`, `QRToken`, `DeviceBinding`, `ScanRateThrottle`, `Flutter` `JWT/refresh`, `PRIVACY`, ``, `no SSO`, `no shared identity`. 
- **GET INJS `edts`**: no SSO dedicated, `authentication._has_role`, `IsEdt*`, `OPERATION_VIEW_ROLES`, `PLANIFICATION_ROLES`, `VALIDATION_ROLES`. 
**Conclusion: `NON CONFORME` SSO; `NON VÉRIFIABLE` IdP externe.** 

---

## 2. Authentification unique cible (SSO) — **OIDC**

### 2.1 Décision recommandée

**OpenID Connect (OIDC) Authorization Code Flow + PKCE**, IdP institutionnel (**INJS SSO**), **RP** SYGET + INJS LMD + Présences QR + Flutter + admin. **`rest_framework_simplejwt`/`JWT` existant non-OIDC gardé temporairement**; **cible retire usage seul JWT** pour humains. **Service accounts `client_credentials`.** 

### 2.2 Flow

`OIDC Authorization Code + PKCE`, `state`, `nonce`, `response_type=code`, `scope=openid profile email`, `prompt`, `redirect_uri`, `/.well-known/openid-configuration`, `authorize`, `token`, `userinfo`, `jwks`, `RS256`, `iss`, `aud`, `azp`, `nonce`, `exp`, `iat`, `nbf`, `id_token`, `access_token`, `refresh_token`. `Bearer`. **Flutter** `AppAuth`/system browser + PKCE. 

### 2.3 Mapping identité

**Stable `sub` OIDC** canonique; ne pas se reposer `email`, `username`. `sub`→`User` INJS LMD + SYGET + Présences QR via `external_id`. `email`+`name`, `given_name`, `family_name`, `preferred_username`, `matricule`, `role` (claim + recompute serveur). **`ExternalEntityMapping`/profils mapping referentiels `doc8`.** `INJS LMD maître identité`: rôles/inscription/status source INJS LMD. SYGET/Présences `provision JIT` no privilege escalation. **`no profile self-elevation`.** 

---

## 3. Identités

- **Humains**: `sub`, `email`, `name`, `matricule`, `type` (ETUDIANT,FORMATEUR,ADMIN,DIRECTION,SECRETARIAT,ENCADRANT,RUP,AUDITEUR,SUPERVISEUR,FINANCE,ARCHIVE,CHEF,INJS,...). **`Auditeur` `matricule`;`Formateur` `numero`.** `injs_*_id`. 
- **SYGET `auth.User` + `AuditeurProfilLMD`, `FormateurProfilLMD`, `Auditeur`, `Formateur`, `apps.auditeurs`, `apps.formations`, `apps.groupes`, `ResponsableUnitePedagogique`, `RUP`.** 
- **INJS LMD `authentication.User`, `Role`, `AUDITEUR`, `FORMATEUR`, `ENCADRANT`, `SUPERVISEUR`, `DIRECTION`, `ADMIN`, `...`, `QRToken`, `badge`.** 
- **Présences QR** participant + encadrant + admin + `DeviceBinding`, `badge`, `Flutter`, `JWT`. 
- **Services** `SYGET_INTEROP_API_TOKEN`, `INJS_LMD_API_TOKEN`, `PRESENCES_QR_WEBHOOK_SECRET`, `client_credentials`, `hmac`, `jeton_hash`, `no secret stored`. 

---

## 4. Rôles & permissions

### 4.1 Rôles SYGET (verifiés `seed_roles`)

`ADMIN_EDT` full; `DIRECTION_EDT` read; `GESTIONNAIRE_EDT` full sauf paramétrage-R no delete `PlanningAuditLog`; `RUP_EDT` un `Module` + `AffectationFormateurGroupe`, `Formateur`, `ResponsableUnitePedagogique`, `module_rup`, `modules_up`, `formateur_eligible_pour_module`, ``. `Superuser`, `is_staff`. **`shared.formations_scope`, `apps.injs_lmd.scope`.** `PERM`, `perms`. 

### 4.2 Rôles INJS LMD (verifiés `authentication.User.Role` 12 + `_has_role` + `IsEdt*` + `OPERATION_VIEW_ROLES` + CURP)

`ADMIN`, `DIRECTION`, `CHEF_INJS_ADMIN`, `INJS_ADMIN`, `CHEF_SECRETARIAT`, `SECRETARIAT`, `FINANCE`, `ARCHIVE`, `ENCADRANT`, `SUPERVISEUR`, `FORMATEUR`, `AUDITEUR`. `IsDFRC→{ADMIN,INJS_ADMIN,CHEF_INJS_ADMIN}`. `EDT` `PLANIFICATION_ROLES={ADMIN,CHEF_INJS_ADMIN,INJS_ADMIN,SECRETARIAT,CHEF_SECRETARIAT,DIRECTION,ENCADRANT}`, `VALIDATION_ROLES={DIRECTION,ADMIN}`, `IsEdtReadOnlyOrPlanification`, `OPERATION_VIEW_ROLES`, `capacite`, `CURP`, `module:web action:operationnel`, ``. 

### 4.3 Présences QR roles

`ADMIN`, `DFRC`→{ADMIN,INJS_ADMIN,CHEF_INJS_ADMIN}, `ENCADRANT`, `SUPERVISEUR`, `FORMATEUR`, `AUDITEUR`, `PARTICIPANT`, ``, `EncadrantSeance`, `DeviceBinding`, ``. `presence force`, `motif`, `scan`, `autoclore`, ``. 

### 4.4 Mapping cible (renvoi doc8 + ``; ne pas inventer; décision institutionnelle)

Map `sub` + roles INJS → SYGET `ADMIN_EDT/DIRECTION_EDT/GESTIONNAIRE_EDT/RUP_EDT` + `perms` + scope + ``. `AUDITEUR`→read student own? `FORMATEUR`→limited + `RUP`? `DIRECTION`→read; `ADMIN/INJS_ADMIN/CHEF_INJS_ADMIN`→admin; `SECRETARIAT/CHEF_SECRETARIAT/ENCADRANT`→planification; `OPERATION_VIEW_ROLES`. **Présences QR independent privileges.** `NON VÉRIFIABLE` exact institutional mapping. 

### 4.5 Permissions

`app.action_model` Django + `RoleProtectedMixin`, `seances.view_seance`, `change_seance`, `add`, `delete`, `formations.*`, `simulation`, `parametrage`, `injs_lmd`, `referentiels`, `groupes`, `auditeurs`, ``, `scope`, ``, `ConsommateurRefuse`, `SYGET_INTEROP_API_TOKEN`, ``. 

---

## 5. Sessions

- **OIDC human session** app session + `id_token`, `access`, `refresh`, `exp`, `nbf`, **revalidate `sub`, `role`, `active`, `aud`, `iss`**, no long-lived. **SYGET session Django + CSRF; INJS LMD JWT+refresh + session; Présences QR JWT+refresh; Flutter secure storage.** 
- `SESSION_COOKIE_HTTPONLY`, `SECURE`, `SameSite=Lax/Strict`, `SameSite=None+Secure` if iframe,`CSRF`, ``. ``. 
- **Short access + refresh rotation, revocation.** 

## 6. Comptes désactivés

- `is_active=False`, `status=INACTIVE`, `DISABLED`, `ARCHIVED`, `AUDITEUR`, ``, `role revoked`. **Reject `sub` disabled**, no new session, invalidate existing, `no JWT long-lived without check`, `no admin self`, `no QR badge`, `no Présences`, `no``, ``. `ConsommateurRefuse`, `Outbox` no delivery disabled, ``.** `auth_db`, `seed`, ``. 

## 7. Déconnexion

- **OIDC RP logout** local + `end_session_endpoint`, `post_logout_redirect_uri`, `id_token_hint`, `revoke access/refresh`, ``. `POST /logout` CSRF SYGET; INJS `POST` logout; Présences; Flutter clear secure. ``. No session after disabled. 

## 8. Comptes de service & inter-app

`client_credentials`, `SYGET_INTEROP_API_TOKEN`, `INJS_LMD_API_TOKEN`, `PRESENCES_QR_WEBHOOK_SECRET`, `QR`, `hmac`, `jeton_hash`, `X-Interop-Token`, `Authorization Bearer`, `X-SYGET-Signature`, `X-Idempotency-Key`, ``, `mTLS`, `no secret`, `no DB`, `no shared`, `Consommateur`, `INTEROP_REPRISE`, ``. `verifier_isolement_interop`, ``. **``.** 

## 9. Sécurité

`OIDC`, `PKCE`, `state`, `nonce`, `JWKS`, `RS256`, `CSRF`, `SameSite`, `no token query prod`, `no``, `no self`, `no secret`, `no`auth_db`, ``, ``, ``, ``, ``, ``, `RBAC`, `scope`, ``, `audit`, ``, ``, `P0`, ``. **``.** 

## 10. Conformité & décisions

**NON CONFORME no-SSO + `auth_db` + JWT not OIDC + `no shared identity` + ``.** ``. ``. **Mission4 mapping.** 

*Fin SPECIFICATION_SSO_SYGET_INJS.md — Mission 3 livrable 7.*
