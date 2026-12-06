# Proposition — Intégration native du Hub SYGET dans INJS LMD

> Réponse à l'exigence « SYGET doit être intégré comme un module natif de navigation
> d'INJS LMD, et non comme une application indépendante intégrée dans une fenêtre ou un
> iframe ». Conformément à la consigne §8, **aucune implémentation ne sera commencée
> avant validation de ce document**.

Date : 2026-12-06 — Branche : `arena/8cd0043a-backend-injs2026` (PR #19)

---

## 1. Comparaison préalable : hubs Présences QR / Scolarité vs SYGET actuel

### 1.1 Comment fonctionnent les hubs natifs existants (constaté dans le code)

| Aspect | Présences QR / Scolarité (natifs) |
|---|---|
| Navigation | Barre latérale **institutionnelle unique** (`components/layout/Sidebar.jsx`) générée depuis `src/menu/arborescence.js` ; sections `presences_qr`, `scolarite` avec enfants (chemins, icônes, descriptions, droits CURP/legacy) |
| Conteneur | Chaque route rend `<ProtectedRoute …><Layout breadcrumb={…}> <PageReact/> </Layout></ProtectedRoute>` (`App.jsx`) — la page s'affiche dans la **zone centrale** du Layout INJS LMD |
| Fenêtres | Composants React natifs (`PresencesHub`, `SeancesRegistre`, `Candidatures`, …) qui consomment des **API JSON** du backend Django INJS LMD (`backend/presences`, `backend/scolarite`) |
| Permissions | Double contrôle : `allowedRoles` + `capacite` côté routeur React, **et** permissions serveur côté API Django |
| Auth | Session unique JWT (access + refresh cookie), `AuthContext` |

### 1.2 État actuel du hub SYGET (à corriger)

| Aspect | SYGET actuel | Écart avec l'exigence |
|---|---|---|
| Navigation | `SygetHub.jsx` est rendu **hors `<Layout>`**, plein cadre, avec **sa propre barre latérale** (7 modules) | ❌ « seconde barre de navigation indépendante », « aucune barre SYGET ne doit se superposer à celle d'INJS LMD » |
| Fenêtres | `<iframe src="/syget-app/…">` (proxy vers epdtinjs, SSO par en-tête) | ❌ « ne pas utiliser une iframe pour simuler une intégration native » |
| Moteur métier | 100 % Django epdtinjs (vues CBV + templates server-rendered + htmx ponctuel) | ✓ à **préserver intégralement** (« conserver Django comme moteur ») |
| Auth | Unique déjà (SSO proxy `X-INJS-LMD-USER`, auto-connexion démo) | ✓ |
| Menus | Section `syget` déjà présente dans `arborescence.js` (7 entrées) | ✓ base saine, à compléter (sous-menus) |

### 1.3 Inventaire exhaustif de SYGET (extrait du code réel `epdtinjs/`)

- **465 routes URL** au total, dont **141 routes métier** (hors admin Django) :
  parametrage 32, injs-lmd 22, formations 19, seances 15, api 13, groupes 12,
  racine 11 (accueil, livrables, admin dashboard, login/logout), auditeurs 7,
  referentiels 5, simulation 5 ; **+ 324 routes admin Django/Unfold**.
- **36 templates** métier (formations 9, seances 5, auditeurs 4, groupes 3,
  injs_lmd 3, simulation 3, referentiels 2, parametrage 1) + `base.html` + admin.
- Fonctionnalités réelles à préserver : planification & génération de séances,
  simulation/dimensionnement, gestion formations/groupes/auditeurs/formateurs,
  salles & sites (paramétrage), contrôles de chevauchements, journal d'audit,
  exports (PDF/Excel) & livrables, référentiels INJS-LMD, synchronisation
  Présences QR (outbox/webhook/pull), administration (volumétrie, RBAC).

---

## 2. Architecture proposée

**Principe retenu : « Django moteur + React navigation »** (le point architectural
du cahier des charges) — on ne reconstruit AUCUNE logique métier en React ; on
intègre le *rendu* des vues Django existantes dans l'expérience de navigation
native d'INJS LMD.

### 2.1 Navigation native (identique aux autres hubs)

1. `SygetHub` (et ses écrans) passent **sous `<Layout>` + `<ProtectedRoute>`** dans
   `App.jsx`, comme `/presences` et `/scolarite` → barre latérale institutionnelle
   unique, fil d'Ariane, topbar INJS LMD. La barre latérale SYGET propre est
   **supprimée**.
2. La section `syget` de `arborescence.js` est complétée avec les **sous-menus
   réels** issus du code epdtinjs (Formations → Programme, Groupes, Planning des
   séances, Chevauchements & Audit ; Paramétrage → 4 onglets + référentiels
   INJS-LMD + synchronisation ; etc.), avec droits CURP alignés sur les
   `permission_required` Django (`formations.view_formation`,
   `seances.view_seance`, `parametrage.view_parametregeneral`, …).
3. Le contrôle d'accès reste **servi côté serveur** : chaque fragment Django est
   rendu avec les permissions RBAC epdtinjs du compte (SSO), les routes React
   gardent `allowedRoles`/`capacite`.

### 2.2 Fenêtres SYGET dans la zone centrale — sans iframe

Remplacement de l'iframe par l'**injection de fragments Django** dans le DOM :

1. **Côté epdtinjs** : nouveau mode de rendu « fragment » (généralisation du mode
   `syget_fenetre_embed` déjà livré) — les pages répondent sans `<html>/<head>/<body>`
   ni chrome : uniquement `<style>` scopés + contenu + scripts, via un template
   `fragment.html` (bloc `content` + assets), déclenché par l'en-tête du proxy.
2. **Côté proxy INJS LMD** (`/syget-app/…`) : inchangé pour la mécanique (SSO,
   CSRF, réécriture d'URL, cookies SameSite=None, no-store) ; il relaie le mode
   fragment et scoppe les `<style>` sous `.syget-fragment` (post-process CSS) pour
   éviter les collisions avec le CSS d'INJS LMD.
3. **Côté React** : composant natif `<FenetreSyget chemin>` qui :
   - `fetch` le fragment (same-origin, credentials), l'injecte dans un conteneur
     `.syget-fragment` de la zone centrale ;
   - ré-exécute les `<script>` du fragment (Bootstrap bundle, jQuery, flatpickr,
     htmx) une fois par session de hub, puis ré-initialise les widgets
     (`flatpickr`, modales) à chaque injection ;
   - **intercepte la navigation interne** (`click` sur `a[href^="/syget-app/"]`,
     `submit` de formulaires, requêtes htmx) → re-fetch de fragments + mise à jour
     de l'URL React (`/syget/…`) : l'utilisateur navigue dans SYGET sans jamais
     quitter le Layout INJS LMD, sans rechargement complet ;
   - gère les exports (blob → téléchargement, PDF → visionneuse native existante
     `_EMBED_EXPORT_SCRIPT` recyclée côté React).

### 2.3 Périmètre à traitement spécifique (documenté, sans perte)

- **Administration Django/Unfold (324 routes)** : CSS/JS tiers massif, non
  scopable proprement en injection DOM. Deux options :
  - **(a) recommandé** : le *tableau de bord* Administration (page SYGET réelle,
    `base.html`) est injecté comme fragment ; les écrans Unfold sous-jacents
    s'ouvrent dans un **conteneur isolé ponctuel** clairement documenté comme
    exception technique (ou onglet navigateur) ;
  - (b) migration progressive de ces écrans vers des pages natives (Phase C).
- **htmx** : une seule page l'utilise (`seances/preview.html`) — htmx est chargé
  dans le runtime fragment et configuré pour rester dans le conteneur.

### 2.4 Ce qui est préservé à 100 % (aucune reconstruction)

Vues, CBV, templates, modèles, services et algorithmes Django epdtinjs :
génération/simulation, contraintes de planification, contrôles de conflits,
workflows de publication (outbox → Présences QR), exports & rapports, permissions
RBAC, journaux d'audit. Le frontend React n'assure que **navigation + injection +
orchestration** ; chaque adaptation est additive (mode fragment) et réversible.

---

## 3. Plan par phases

| Phase | Contenu | Livrables |
|---|---|---|
| **A — Intégration native (cible du cahier des charges)** | Hub sous `<Layout>`, sidebar SYGET propre supprimée, sous-menus dans `arborescence.js`, mode fragment epdtinjs, proxy scopé CSS, `<FenetreSyget>` runtime (navigation interne, formulaires, exports, modales), panneaux natifs Interop/Outbox conservés, admin traité selon §2.3(a) | 7 modules + sous-menus navigables nativement, auth unique, permissions serveur |
| **B — Nativisation progressive (optionnelle, par écran)** | Écrans à plus forte valeur ajoutée reconvertis en composants React consommant les API JSON existantes (`/api/formations/`, `/api/seances/`, `api/interop/*`) — le Django reste le moteur | Accueil SYGET, registre Interop (déjà natifs) puis écrans choisis avec vous |
| **C — Convergence comptes/rôles (optionnelle)** | Alignement des comptes epdtinjs sur les comptes institutionnels INJS LMD (provisioning), pour que les permissions SYGET soient gérées centralement | SSO 1:1 sans comptes locaux |

## 4. Risques & mitigations

| Risque | Impact | Mitigation |
|---|---|---|
| Collision CSS Bootstrap 5.3 (SYGET) ↔ CSS INJS LMD | Cassure visuelle des deux côtés | Scopage `.syget-fragment` côté proxy + audit visuel des 10 captures de référence |
| jQuery/Bootstrap/htmx dans le DOM React | Comportements inattendus, fuites mémoire | Runtime d'injection unique, nettoyage (`destroy`) au démontage, conteneur isolé du sous-arbre React |
| Formulaires Django multi-étapes / redirections 302 | Perte du contexte de navigation | Interception submit → fetch follow-redirect en mode fragment ; file d'Ariane conservée côté React |
| Modales & flatpickr ré-initialisés à chaque injection | Widgets inertes | Ré-init systématique post-injection (hook `MutationObserver`) |
| Écrans Unfold (admin) non scopables | Régression visuelle si injectés | Exception documentée §2.3(a), puis Phase C |
| Double source de menus (arborescence vs routes epdtinjs) | Menus obsolètes si SYGET évolue | Test de cohérence automatique : chaque entrée `syget.*` doit résoudre une route epdtinjs existante (CI) |

## 5. Tests à réaliser

1. **Profils multiples** (exigence §7) : `admin` (ADMIN), `rup_pedago` (RUP_EDT),
   DIRECTION, SECRETARIAT — chaque profil ne voit que les menus/fenêtres autorisés
   (côté React ET côté Django : fragment 403/redirect si non autorisé).
2. **Navigation** : depuis le tableau de bord INJS LMD → Hub SYGET → chaque module
   et sous-menu ; aller-retour SYGET ↔ Présences QR ↔ Scolarité **sans nouvelle
   connexion** ; fil d'Ariane ; URL React synchronisée.
3. **Non-régression fonctionnelle SYGET** : CRUD formations/groupes/auditeurs,
   génération de séances, simulation, chevauchements, audit, exports PDF/Excel,
   livrables, paramétrage (4 onglets), référentiels INJS-LMD, synchronisation
   Présences QR (publication → outbox → pull INJS → registre).
4. **Automatisés** : pytest epdtinjs (mode fragment : 2337+ cas existants +
   nouveaux cas « rendu fragment sans chrome ni `<html>` »), `manage.py test syget`
   (proxy : scopage CSS, en-têtes), vitest (`FenetreSyget` : injection,
   interception navigation, soumission formulaire ; `arborescence` : cohérence des
   chemins SYGET ; fumée `App.jsx` sous `/syget`).
5. **Visuel** : les 10 captures de production restent la référence du *contenu*
   des fenêtres (harmonisation déjà livrée), chrome INJS LMD en plus.

## 6. Question de validation (bloquante)

Le point §2.3 (administration Django/Unfold) est le seul écart résiduel possible à
la règle « aucune iframe » : option **(a)** conteneur isolé ponctuel pour les
écrans Unfold uniquement (recommandé, pragmatique) ou option **(b)** nativisation
Phase C (plus long) ?
