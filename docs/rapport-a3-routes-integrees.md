# Rapport A3 — routes métier SYGET intégrées en rendu fragment

> Généré par `scripts/verifier_fragments_syget_a3.py` (base-url http://127.0.0.1:3000,
> profil `admin`). Inventaire réel du résolveur epdtinjs : aucune route
> inventée, aucune omise (les exclues sont listées ci-dessous).

## Synthèse

- Routes métier **vérifiées** : **41** — 41 conformes (fragments 29, fichiers 12, htmx 0), 0 en anomalie.
- Exclues (documentées) : admin Django/Unfold **325**, authentification **2**,
  API JSON **28**, écriture seule (POST/DELETE, vérifiées par familles représentatives A1/A5) **64**.
- Non instanciables avec les PK de démo (paramètre sans donnée) : 5.

## Résultats par famille

| Famille | Routes | Conformes | Anomalies |
|---|---|---|---|
| racine | 1 | 1 | 0 |
| accueil | 1 | 1 | 0 |
| livrables | 1 | 1 | 0 |
| parametrage | 1 | 1 | 0 |
| referentiels | 2 | 2 | 0 |
| formations | 9 | 9 | 0 |
| auditeurs | 6 | 6 | 0 |
| groupes | 4 | 4 | 0 |
| seances | 11 | 11 | 0 |
| simulation | 3 | 3 | 0 |
| interop-injs-lmd | 2 | 2 | 0 |

## Détail des routes vérifiées

Catégories : `fragment` = page injectable conforme ; `fichier` = téléchargement
(export Excel/PDF/DOCX/ZIP, flux binaire servi tel quel) ; `htmx` = partiel de swap.

| Route | URL de démo | Famille | HTTP | Catégorie | Verdict |
|---|---|---|---|---|---|
| `` | `` | racine | 200 | fragment | ✅ conforme |
| `accueil/` | `accueil/` | accueil | 200 | fragment | ✅ conforme |
| `livrables/` | `livrables/` | livrables | 200 | fragment | ✅ conforme |
| `parametrage/` | `parametrage/` | parametrage | 200 | fragment | ✅ conforme |
| `referentiels/modules/` | `referentiels/modules/` | referentiels | 200 | fragment | ✅ conforme |
| `referentiels/types/` | `referentiels/types/` | referentiels | 200 | fragment | ✅ conforme |
| `formations/` | `formations/` | formations | 200 | fragment | ✅ conforme |
| `formations/formateurs/import/` | `formations/formateurs/import/` | formations | 200 | fragment | ✅ conforme |
| `formations/formateurs/` | `formations/formateurs/` | formations | 200 | fragment | ✅ conforme |
| `formations/create/` | `formations/create/` | formations | 200 | fragment | ✅ conforme |
| `formations/<int:pk>/` | `formations/1/` | formations | 200 | fragment | ✅ conforme |
| `formations/<int:pk>/up/` | `formations/1/up/` | formations | 200 | fragment | ✅ conforme |
| `formations/<int:pk>/export/auditeurs/` | `formations/1/export/auditeurs/` | formations | 200 | fichier | ✅ conforme |
| `formations/<int:pk>/edit/` | `formations/1/edit/` | formations | 200 | fragment | ✅ conforme |
| `formations/<int:pk>/modules/<int:module_pk>/edit/` | `formations/1/modules/1/edit/` | formations | 200 | fragment | ✅ conforme |
| `auditeurs/` | `auditeurs/` | auditeurs | 200 | fragment | ✅ conforme |
| `auditeurs/create/` | `auditeurs/create/` | auditeurs | 200 | fragment | ✅ conforme |
| `auditeurs/import/` | `auditeurs/import/` | auditeurs | 200 | fragment | ✅ conforme |
| `auditeurs/import/rapport/` | `auditeurs/import/rapport/` | auditeurs | 200 | fragment | ✅ conforme |
| `auditeurs/<int:pk>/` | `auditeurs/1/` | auditeurs | 200 | fragment | ✅ conforme |
| `auditeurs/<int:pk>/update/` | `auditeurs/1/update/` | auditeurs | 200 | fragment | ✅ conforme |
| `groupes/formation/<int:formation_pk>/` | `groupes/formation/1/` | groupes | 200 | fragment | ✅ conforme |
| `groupes/<int:groupe_pk>/export/auditeurs/` | `groupes/1/export/auditeurs/` | groupes | 200 | fichier | ✅ conforme |
| `groupes/<int:groupe_pk>/config/` | `groupes/1/config/` | groupes | 200 | fragment | ✅ conforme |
| `groupes/<int:groupe_pk>/membres/` | `groupes/1/membres/` | groupes | 200 | fragment | ✅ conforme |
| `seances/audit/` | `seances/audit/` | seances | 200 | fragment | ✅ conforme |
| `seances/chevauchements/` | `seances/chevauchements/` | seances | 200 | fragment | ✅ conforme |
| `seances/formation/<int:formation_pk>/export/` | `seances/formation/1/export/` | seances | 200 | fichier | ✅ conforme |
| `seances/formation/<int:formation_pk>/export-pdf/` | `seances/formation/1/export-pdf/` | seances | 200 | fichier | ✅ conforme |
| `seances/formation/<int:formation_pk>/export-pdf-zip/` | `seances/formation/1/export-pdf-zip/` | seances | 200 | fichier | ✅ conforme |
| `seances/formation/<int:formation_pk>/export-zip/` | `seances/formation/1/export-zip/` | seances | 200 | fichier | ✅ conforme |
| `seances/formation/<int:formation_pk>/module/<int:module_pk>/synthese-docx/` | `seances/formation/1/module/1/synthese-docx/` | seances | 200 | fichier | ✅ conforme |
| `seances/groupe/<int:groupe_pk>/` | `seances/groupe/1/` | seances | 200 | fragment | ✅ conforme |
| `seances/groupe/<int:groupe_pk>/export/` | `seances/groupe/1/export/` | seances | 200 | fichier | ✅ conforme |
| `seances/groupe/<int:groupe_pk>/export-pdf/` | `seances/groupe/1/export-pdf/` | seances | 200 | fichier | ✅ conforme |
| `seances/groupe/<int:groupe_pk>/module/<int:module_pk>/synthese-docx/` | `seances/groupe/1/module/1/synthese-docx/` | seances | 200 | fichier | ✅ conforme |
| `simulation/` | `simulation/` | simulation | 200 | fragment | ✅ conforme |
| `simulation/formation/<int:formation_id>/chiffres/` | `simulation/formation/1/chiffres/` | simulation | 200 | fichier | ✅ conforme |
| `simulation/formations/search/` | `simulation/formations/search/` | simulation | 200 | fichier | ✅ conforme |
| `injs-lmd/referentiel/` | `injs-lmd/referentiel/` | interop-injs-lmd | 200 | fragment | ✅ conforme |
| `injs-lmd/synchronisation/` | `injs-lmd/synchronisation/` | interop-injs-lmd | 200 | fragment | ✅ conforme |

## Routes exclues (périmètre documenté)

- **Admin Django/Unfold (325)** : traitement spécifique — tableau de bord
  Administration injecté en fragment, écrans Unfold ouverts en onglet dédié (réserve A1 §3.3).
- **Authentification (2)** : `login/`, `logout/` — jamais affichés : SSO
  INJS LMD (authentification unique, en-tête X-INJS-LMD-USER du proxy).
- **API JSON (28)** : consommées directement (registre Interop, outbox,
  formations/groupes pour les sélecteurs) — pas de rendu HTML fragment.
- **Écriture seule (64)** : POST/PUT/DELETE (suppressions, toggles,
  auto-génération, imports POST, relance outbox…) — non testées en GET pour ne pas
  altérer les données de démo ; le cycle écriture complet (POST → 302 → fragment) est
  validé par familles représentatives (rapport A1 §2 : jours fériés, formulaires de
  formation) et par les suites automatisées.

### Liste des routes d'écriture (non GET)

- `auditeurs/<int:pk>/delete/`
- `formations/<int:formation_pk>/up/groupe/<int:groupe_pk>/module/<int:module_pk>/affectation/  (405 en GET)`
- `formations/<int:pk>/delete/`
- `formations/<int:pk>/inscriptions/<int:auditeur_pk>/delete/`
- `formations/<int:pk>/inscriptions/add/  (405 en GET)`
- `formations/<int:pk>/inscriptions/copier/`
- `formations/<int:pk>/modules/<int:module_pk>/delete/`
- `formations/<int:pk>/modules/add/  (405 en GET)`
- `formations/<int:pk>/periodes/<int:periode_pk>/delete/`
- `formations/<int:pk>/periodes/add/  (405 en GET)`
- `groupes/<int:groupe_pk>/delete/`
- `groupes/<int:groupe_pk>/membres/<int:auditeur_pk>/delete/`
- `groupes/formation/<int:formation_pk>/assurer-homologues/  (405 en GET)`
- `groupes/formation/<int:formation_pk>/auto/`
- `groupes/formation/<int:formation_pk>/creer/  (405 en GET)`
- `groupes/formation/<int:formation_pk>/normaliser-noms/  (405 en GET)`
- `groupes/formation/<int:formation_pk>/planning/  (405 en GET)`
- `groupes/formation/<int:formation_pk>/reporter-depuis-source/  (405 en GET)`
- `injs-lmd/formateurs/indisponibilites/<int:pk>/supprimer/  (405 en GET)`
- `injs-lmd/formations/<int:formation_pk>/importer-maquette/  (405 en GET)`
- `injs-lmd/formations/<int:formation_pk>/qualification-lmd/  (405 en GET)`
- `injs-lmd/referentiel/importer/  (405 en GET)`
- `injs-lmd/synchronisation/groupe/<int:groupe_pk>/publier/`
- `injs-lmd/synchronisation/outbox/relancer/`
- `injs-lmd/synchronisation/seance/<int:seance_pk>/publier/`
- `injs-lmd/synchronisation/seance/<uuid:seance_uuid>/depublier/`
- `parametrage/batiments/<int:pk>/delete/`
- `parametrage/batiments/<int:pk>/toggle-actif/`
- `parametrage/batiments/<int:pk>/update/  (405 en GET)`
- `parametrage/batiments/create/  (405 en GET)`
- `parametrage/grades/<int:pk>/delete/`
- `parametrage/grades/create/  (405 en GET)`
- `parametrage/jours-feries/<int:pk>/delete/`
- `parametrage/jours-feries/create/  (405 en GET)`
- `parametrage/modules/associer/  (405 en GET)`
- `parametrage/modules/create/  (405 en GET)`
- `parametrage/parametres-defaut/update/  (405 en GET)`
- `parametrage/parametres-formation/update/  (405 en GET)`
- `parametrage/parametres/update/  (405 en GET)`
- `parametrage/periodes-disponibilite-sites/<int:pk>/delete/`
- `parametrage/periodes-disponibilite-sites/<int:pk>/update/  (405 en GET)`
- `parametrage/periodes-disponibilite-sites/create/  (405 en GET)`
- `parametrage/salles/<int:pk>/delete/`
- `parametrage/salles/<int:pk>/toggle-actif/`
- `parametrage/salles/<int:pk>/update/  (405 en GET)`
- `parametrage/salles/create/  (405 en GET)`
- `parametrage/sites/<int:pk>/delete/`
- `parametrage/sites/<int:pk>/toggle-actif/`
- `parametrage/sites/<int:pk>/update/  (405 en GET)`
- `parametrage/sites/create/  (405 en GET)`
- `parametrage/types/<int:pk>/delete/`
- `parametrage/types/<int:pk>/update/  (405 en GET)`
- `parametrage/types/create/  (405 en GET)`
- `parametrage/vagues/<int:pk>/delete/`
- `parametrage/vagues/create/  (405 en GET)`
- `referentiels/modules/<int:pk>/delete/`
- `referentiels/modules/<int:pk>/update/  (405 en GET)`
- `referentiels/modules/create/  (405 en GET)`
- `seances/<int:pk>/delete/`
- `seances/<int:pk>/update/  (405 en GET)`
- `seances/groupe/<int:groupe_pk>/create/  (405 en GET)`
- `seances/groupe/<int:groupe_pk>/preview-htmx/  (405 en GET)`
- `simulation/scenarios/<int:pk>/delete/`
- `simulation/scenarios/save/  (405 en GET)`

### Routes non instanciables avec les PK de démo

- `formations/<int:pk>/periodes/<int:periode_pk>/edit/`
- `injs-lmd/formateurs/<int:formateur_pk>/indisponibilites/`
- `livrables/telecharger/<slug:slug>/`
- `parametrage/modules/associations-niveaux/<int:association_id>/delete/`
- `parametrage/modules/associations/<int:association_id>/delete/`
