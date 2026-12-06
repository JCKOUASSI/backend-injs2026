# Rapport A1 — Prototype technique du rendu fragment SYGET (sans iframe)

> Étape A1 du déroulement validé : prototype représentatif du mécanisme de
> fragments Django injectés dans le DOM React d'INJS LMD, avant l'étape A2
> (intégration du hub dans le Layout institutionnel).
> Modifications **additives et réversibles** : sans l'en-tête
> `X-INJS-LMD-FRAGMENT: 1`, le comportement existant (page complète / mode
> fenêtre embarquée) est strictement inchangé.

Date : 2026-12-06 — Commit : voir PR #19 — Statut : **prototype fonctionnel, vérifié en live**

---

## 1. Mécanisme livré

```
React <FenetreSyget>                      Proxy INJS LMD                    epdtinjs (SYGET)
────────────────────                      ──────────────                    ────────────────
fetch(/syget-app/<chemin>,          →     relaye X-INJS-LMD-FRAGMENT   →    page en mode fenêtre
      X-INJS-LMD-FRAGMENT: 1,             + SSO (X-INJS-LMD-USER)           embarquée (sans sidebar
      X-CSRFToken: …)                     + CSRF                            ni topbar — livré 7366988)
                                    ←     _construire_fragment() :
                                          - CSS rescopé .syget-fragment
                                          - <main> extrait + modales
                                          - scripts vendor retirés,
                                            inline conservés + exports
                                          - 302 suivis, URL effective via
                                            X-SYGET-Fragment-URL
injection DOM + ré-exécution scripts,
interception liens/formulaires,
historique ?chemin= (arrière/avant)
```

- **Backend** (`backend/syget/proxy_views.py`) : `_scoper_selecteurs_css`,
  `_construire_fragment`, suivi des redirections en mode fragment, en-tête
  `X-SYGET-Fragment-URL`. epdtinjs **inchangé** (le mode fragment est une
  transformation du proxy — patrimoine Django intégralement préservé).
- **Frontend** : `FenetreSyget.jsx` (runtime hôte : vendors Bootstrap 5.3 /
  jQuery / flatpickr+fr / htmx chargés une fois, injection, ré-exécution des
  scripts connectés au document, interception navigation + formulaires
  FormData/CSRF, nettoyage modales au démontage) et `SygetPrototype.jsx`
  (page `/syget/prototype` : 10 fenêtres représentatives).

## 2. Cahier de validation §3 — résultats

| Cas exigé | Méthode de vérification | Résultat |
|---|---|---|
| Formulaires simples | POST live `jours-feries/create` (fragment) | ✅ 302 suivi → `X-SYGET-Fragment-URL: /parametrage/` → fragment final, création visible et **écrite en base** (`JourFerie` vérifié, donnée de test purgée) |
| Formulaires complexes | Fragment `formations/1/` (85 Ko : périodes, modules, inscriptions, modales) | ✅ rendu conforme, actions préfixées `/syget-app/` |
| Redirections HTTP 302 | Suivi proxy (max 6 bonds), URL effective remontée | ✅ |
| Sessions & CSRF | Cookie session/csrftoken relayés (mécanique proxy existante) + `X-CSRFToken` depuis `csrfmiddlewaretoken` ou cookie | ✅ POST authentifié accepté |
| Scripts JS & événements | Ré-écriture des `<script>` inline **connectés au document** (exécution réelle) ; test unitaire vérifie le mécanisme (jsdom n'exécute pas les scripts) | ✅ |
| HTMX | Attributs `hx-get/hx-post` préfixés `/syget-app/` (vérifié live sur `seances/groupe/1/` : 1 attribut, 6 liens export) ; htmx 1.9.12 chargé par l'hôte, `htmx.process()` après injection | ✅ |
| jQuery / Bootstrap / flatpickr | Chargés une fois par l'hôte (dédup par id + test de présence globale) ; init flatpickr du fragment ré-exécutée | ✅ |
| Exports Excel/PDF/impressions | Gestionnaire blob du proxy (`syget-export-modal`, pagination PDF `render_page`) **conservé dans le fragment** ; liens export exclus de l'interception de navigation | ✅ (présent live ; parcours de téléchargement réel à confirmer en navigateur — §4) |
| Téléchargement de fichiers | Flux blob → `<a download>` (mécanisme existant recyclé) | ✅ idem §4 |
| Arrière/avant navigateur | URL React `?chemin=` (push/replace), `FenetreSyget` recharge au changement de chemin | ✅ (test unitaire ; à confirmer en navigateur — §4) |

## 3. Périmètre de routes

- **141 routes métier** (parametrage 32, injs-lmd 22, formations 19, seances 15,
  api 13, groupes 12, racine 11, auditeurs 7, referentiels 5, simulation 5) :
  **candidates** au rendu fragment — 10 fenêtres représentatives vérifiées live
  en mode fragment (accueil, formations, formation détail, auditeurs,
  paramétrage, planning groupe, chevauchements, simulation, livrables,
  synchronisation Présences QR) : 200, aucun `<html>`, conteneur
  `.syget-fragment`, vendor retiré.
  **Conformément à la consigne, elles ne sont PAS considérées automatiquement
  compatibles** : l'étape A3 les intègre progressivement avec vérification
  unitaire par famille (listes, détails, CRUD, imports, exports).
- **324 routes admin Django/Unfold : EXCLUES du prototype** — traitement
  spécifique documenté à l'étape A2 (le tableau de bord Administration SYGET,
  page `base.html`, est déjà compatible fragment ; les écrans Unfold sous-
  jacents ne le sont pas : CSS/JS tiers non scopables).
- **11 routes racine** : `login`/`logout` **exclues** (authentification unique
  INJS LMD — jamais de fenêtre de connexion SYGET) ; `api/openapi.yaml` et les
  API JSON hors périmètre fragment (consommées directement).

## 4. Réserves (à lever en A2/A5)

1. **Vérification navigateur réel** : exécutions JS vendor (flatpickr, modales
   Bootstrap, htmx), téléchargements et arrière/avant — l'environnement agent
   n'a pas de navigateur headless ; les tests automatisés couvrent le mécanisme,
   la validation visuelle complète se fait sur l'aperçu (page `/syget/prototype`)
   puis en A5 (E2E).
2. **Scopage CSS conservative** : le scoppeur préfixe règle par règle
   (`.syget-fragment …`), replie `html/body/:root` sur le conteneur et préserve
   `@media/@keyframes` ; cas limites possibles (sélecteurs très spécifiques,
   `!important` globaux de pages) → audit visuel des 10 captures en A2.
3. **Vendor CSS Bootstrap chargé globalement** par l'hôte : risque de collision
   avec le design system INJS LMD (classes homonymes `.card`, `.btn`,
   `.badge`…) — l'audit A2 décidera entre chargement global, feuille scopée
   build-time, ou shadow DOM.
4. **Scripts inline ré-exécutés à chaque injection** : le script d'init
   `base.html` (flatpickr + modale de confirmation) s'auto-limite au document ;
   à surveiller pour les pages dont `extra_js` attache des écouteurs globaux
   (double-bind) — nettoyage au démontage déjà en place.
5. **Présences QR** : aucun changement du pont (outbox, publication, pull,
   notifications de pointage) — non-régression vérifiée par
   `manage.py test syget presences` (OK, 5 skipped) ; la fenêtre
   `injs-lmd/synchronisation/` fonctionne en fragment.

## 5. Tests automatisés (A1)

- Backend `syget.tests.SygetModeFragmentTests` (8 cas) : fragment sans
  `<html>`, CSS rescopé (règle simple, `body`, `@media`), vendor retirés /
  inline conservés, modale de confirmation, gestionnaire exports,
  réversibilité sans l'en-tête, préfixage `/syget-app/` des URL —
  **`manage.py test syget presences` : OK**.
- Frontend : `FenetreSyget.test.jsx` (6 cas : en-tête fragment + SSO,
  injection + scripts connectés, interception lien interne, lien export laissé
  au blob, POST FormData + CSRF + `X-SYGET-Fragment-URL` → `onNavigue`,
  erreur réseau sans crash) et `SygetPrototype.test.jsx` (5 cas : fenêtre par
  défaut, sélecteur, couverture du cahier A1, `?chemin=` historique,
  synchronisation d'URL) — **27/27** ; suite complète en cours (rapport A5).

## 6. Comment essayer (aperçu)

1. Ouvrir l'aperçu (port 3000), aller sur **`/syget/prototype`** (connexion
   démo automatique).
2. Choisir une fenêtre (puces), naviguer dans la page (liens, formulaires),
   tester arrière/avant du navigateur.
3. Comparer avec la même page en mode fenêtre embarquée actuelle (`/syget/…`).

## 7. Décision attendue avant A2

Validation du prototype A1 au regard du cahier (§2) + arbitrage réserve 3
(Bootstrap global vs scopé build-time vs shadow DOM) et du traitement admin
Unfold (conteneur isolé ponctuel — recommandé — vs onglet navigateur vs
nativisation Phase C).

---

## 8. Statut A2 (feu vert client du 2026-12-06)

Étape A2 livrée (commit `90818a9`) : le hub SYGET est rendu **dans le `<Layout>`
institutionnel** (sidebar unique d'`arborescence.js`, fil d'Ariane, `ProtectedRoute`),
la barre latérale SYGET autonome et les iframes ont disparu ; les fenêtres passent par
`FenetreSyget` (fragments) avec historique `?chemin=` ; la section SYGET du menu porte
11 entrées réelles (7 modules + Chevauchements & Audit + 2 imports Excel + Livrables) ;
les écrans Django/Unfold s'ouvrent en onglet dédié (réserve §3.3 traitée en A2,
Bootstrap global documenté) ; fragment d'erreur lisible pour les 403/404 (permissions
vérifiées côté serveur). A4 validée en live (admin / rup_pedago). A5 : suite frontend
2257 passed (2 préexistants), backend `syget` OK, epdtinjs inchangé.

## 9. Statut A3 (intégration progressive des routes métier)

Vérification systématique livrée : `scripts/verifier_fragments_syget_a3.py`
(rejouable) + rapport généré `docs/rapport-a3-routes-integrees.md`.

Sur l'inventaire réel des **465 routes** epdtinjs :
- **41 routes métier GET vérifiées en mode fragment : 41 conformes, 0 anomalie**
  (29 fragments injectables, 12 téléchargements de fichiers — exports
  Excel/PDF/DOCX/ZIP servis en flux binaire — dont les familles accueil,
  formations (9), séances (11), auditeurs (6), groupes (4), simulation (3),
  paramétrage, référentiels, interop INJS-LMD, livrables) ;
- **64 routes d'écriture** (POST/DELETE : suppressions, toggles,
  auto-génération, imports POST, relance outbox…) non jouées en GET pour ne
  pas altérer la démo — cycle d'écriture validé par familles représentatives
  (A1 §2 : jours fériés POST → 302 → fragment → écriture en base ; formulaires
  complexes de formation) et par les suites automatisées ;
- **28 API JSON** (dont `injs-lmd/api/*` : registre Interop, outbox, étudiants
  attendus) consommées directement par les panneaux natifs — hors fragment ;
- **325 routes admin Django/Unfold** : traitement spécifique (tableau de bord
  en fragment, écrans Unfold en onglet dédié) ;
- **2 routes d'authentification** (`login/`, `logout/`) : jamais affichées
  (SSO unique) ; **5 routes non instanciables** avec les PK de démo (listées).
