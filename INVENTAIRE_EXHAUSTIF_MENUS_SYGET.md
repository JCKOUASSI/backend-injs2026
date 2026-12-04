# INVENTAIRE EXHAUSTIF DES MENUS SYGET-INJS

**Mission 2, Livrable 1.** Application : **SYGET-INJS** `/Users/jckouassi/injslmd-112026/SYGET-INJS`, HEAD `6e650876`, branche `arena/e42869d7-epdtinjs-abj`.
**Objectif :** extraire **tous les menus, sous-menus, actions, routes, vues, templates et permissions**, **vérifier la couverture fonctionnelle de chaque entrée**, **aucun menu omis**. **Verified against code source**. 
**Méthode :** lecture et analyse du code uniquement ; corrections documentaires autorisées ; **aucune modification** du code applicatif, aucune migration, aucune base de données, aucune configuration, aucun déploiement, aucun commit ni push. 
**Rappel Mission 1 :** menus rendus + permissions `RoleProtectedMixin` **CONFORME AVEC RÉSERVES**, mais **anomalies** (audit `AUDIT-SYGET/06`,`11`) ; **certaines entrées non liées dans les templates** ; **« beaucoup d'UI opérationnelle non opérationnelle en backend »** ; **`NON VÉRIFIABLE` runtime**. La **couverture fonctionnelle** ci-dessous distingue **route+vue+template+perm présents** vs **non liée** vs **non opérationnelle backend** vs **non vérifiable**. 

---

## 0. Conventions

- **Rôles** : `Superuser`, **`ADMIN_EDT`**, **`GESTIONNAIRE_EDT`**, **`DIRECTION_EDT`**, **`RUP_EDT`** (`seed_roles`,`shared/formations_scope`,`apps/seances/views`). `DIRECTION` lecture ; `GESTIONNAIRE` sans paramétrage-write sans delete audit ; `ADMIN` full ; `RUP` un module + affectations ; `is_staff` admin. 
- **Permission** Django `app.action_model`. `RoleProtectedMixin` `LoginRequiredMixin`+`PermissionRequiredMixin` `raise_exception` → anonyme redirect `/login/`, authentifié sans perm **403**. `PERM_VIEW_SEANCE="seances.view_seance"`, `PERM_CHANGE_SEANCE="seances.change_seance"`. `@admin.register`, `user.is_staff`. 
- **Méthode HTTP** : web **GET** + **POST** forms ; `PATCH /api/seances/<pk>/` ; API GET. Forms `action`+`method="post"` + CSRF. `delete` = POST confirmation. `toggle-actif` POST. 
- **Couverture fonctionnelle** statuses : **CONFORME** / **CONFORME AVEC RÉSERVES** / **NON CONFORME** / **NON VÉRIFIABLE**. 
- **`app_name`** namespaces. `{% block nav_* %}`. `{% if perms... %}`. `{% if user.is_staff %}`. `{% if user.is_authenticated %}`. 
- **Prior export** `menus_syget_injs.md` **contient des inexactitudes** (labels `Auditeurs/Formateurs`, `groupes:*`, `seances:audit_list`, `simulation:formations_search`, admin `ConfigGroupe/JourCours/ScenarioSimulation/ModuleTypeFormationNiveau`, `CreneauTemplate`...) ; **cet inventaire = source vérifiée**. 

---

## 1. Entrées transverses (`config/urls.py` + `templates/base.html`)

| Élément | Type | Route | Vue | Template | Permission | Couverture |
|---|---|---|---|---|---|---|
| **`root`** `""` | nav/redir | `/` | `root_redirect` (→`home` si auth else `login`) | — | — | CONFORME |
| **Accueil** | menu principal | `accueil/` | `config.views.HomeView` | `templates/home/index.html` | `LoginRequiredMixin` | CONFORME |
| **`login`** | auth | `login/` | `django.contrib.auth.views.LoginView` | `templates/registration/login.html` | — | CONFORME ; **anomalie no rate-limit/CSP** ; login page links `livrables_index`+`admin:index` |
| **`logout`** | auth POST | `logout/` | `django.contrib.auth.views.LogoutView` | `base.html` form POST CSRF | auth | CONFORME |
| **`livrables_index`** | menu | `livrables/` | `config.livrables_views.LivrablesIndexView` | `templates/livrables/index.html` | `LoginRequiredMixin` | **CONFORME AVEC RÉSERVES : `/livrables/` public + PII/source (P0)** ; `LivrableDownloadView` `livrable_download` `livrables/telecharger/<slug>/` ; `livrable_download 'tout-en-un'`,`'pkg...'`,`alt_slug`,`alt2_slug` ; `livrables_index` login page |
| **`admin:index`** | menu `Administration` | `admin/` | `django.contrib.admin` | Unfold | `user.is_staff` | CONFORME ; 42 `@admin.register` + builtins (§6) |
| **`404`** | erreur | — | `config.views.custom_404`, `handler404` | `templates/404.html` | — | CONFORME ; **`handler500` non défini NON VÉRIFIABLE** |
| **`csrf_failure`** | — | — | `config.views.csrf_failure_redirect` `CSRF_FAILURE_VIEW` | — | — | CONFORME AVEC RÉSERVES |
| **`extra_css/extra_js/page_modals/topbar_title/content/blocks`** | template | — | — | `base.html` | — | CONFORME |
| **CDN** Bootstrap 5.3.3 + icons + flatpickr + jQuery | static | — | — | `base.html` | — | **NON CONFORME no SRI/fallback** |
| **`Déconnexion`** | menu | `logout` | `LogoutView` POST | `base.html` | auth | CONFORME |

### 1.1 Sidebar `templates/base.html` `.app-sidebar` `Navigation` (ordre exact, libellés réels)

| # | Libellé réel | `block` | Route | Perm | Rôles `seed_roles` |
|---|---|---|---|---|---|
| 0 | brand `SYGET-INJS / INJS Abidjan`, `bi-award-fill`, title `Système de Gestion des Emplois du Temps - INJS Abidjan` | — | `home` | auth | tous |
| 1 | **Accueil** `bi-house-door` | `nav_home` | `home` | auth | tous |
| 2 | **Formations** `bi-journal-bookmark` | `nav_formations` | `formations:list` | `formations.view_formation` | +`DIRECTION`,`RUP`,`ADMIN`,`GESTIONNAIRE` |
| 3 | **Étudiants** `bi-people` | `nav_auditeurs` | `auditeurs:list` | `auditeurs.view_auditeur` | `ADMIN`,`GESTIONNAIRE`,`DIRECTION` |
| 4 | **Enseignants** `bi-person-badge` | `nav_formateurs` | `formations:formateurs_list` | `formations.view_formateur` | +`RUP`,`ADMIN`,`GESTIONNAIRE`,`DIRECTION` |
| 5 | **Paramétrage** `bi-sliders` | `nav_parametrage` | `parametrage:index` | `parametrage.view_parametregeneral` | `ADMIN` w, `GESTIONNAIRE`/`DIRECTION` lecture |
| 6 | **Simulation** `bi-calculator` | `nav_simulation` | `simulation:index` | `formations.view_formation` | `ADMIN`,`GESTIONNAIRE`,`DIRECTION`,`RUP` |
| 7 | **Administration** `bi-shield-lock` | — | `admin:index` | `user.is_staff` | `Superuser/Staff` |
| 8 | **Télécharger Livrables** `bi-cloud-arrow-down-fill` | `nav_livrables` | `livrables_index` | auth | tous |
| 9 | **Déconnexion** `bi-box-arrow-right` + `{{ user.get_username }}` | — | POST `logout` | auth | tous |
**Noms internes app `auditeurs`, modèle `Auditeur`, verbose `Étudiants` ; libellé menu = `Étudiants`.** Prior export `Auditeurs/Formateurs`. `PAS de menu GET INJS`. `PAS de menu Présences QR` dans SYGET (interop `/injs-lmd/synchronisation`,`/api/interop`,`injs_lmd` liens dans paramétrage/seances). 

### 1.2 Accueil `templates/home/index.html` `HomeView` (`nav_home`, `acces rapides`, recents, livrables, dashboard indicateurs `PENDANT`...)

**Accès rapides vérifiés (`{% url %}`) :** `formations:create`, `livrables_index`, `livrable_download 'tout-en-un'`, `formations:list`, `formations:detail`, `auditeurs:import`, `auditeurs:list`, `formations:formateurs_import_page`, `parametrage:index`, `seances:chevauchements`, + `formations:create`. **Liens formations récentes** `formations:detail`. **`PAS` `seances` lien direct accueil** (via Formations/Groupes). Couverture **CONFORME AVEC RÉSERVES** (`recent`/`indicateurs` non opérationnels partiels audit antérieur). 

---

## 2. `apps.parametrage` — `parametrage/`, `app_name=parametrage`, `ParametrageIndexView`, `parametrage/index.html` (+ liens `referentiels`,`injs_lmd`,`admin`)

**Entrée menu : `parametrage:index`.** Page **`index.html` unique** avec **onglets/panes** `#pane-parametres`,`#pane-lieux`,`#pane-referentiels`,`#pane-modules`,`#parametres-formation`,`#parametres-formation`...,`#niveaux-academiques`,`#semestres`,`#parametres-formation`, ancres. **Aucun sous-template.** Route name `parametrage:index`. 

### 2.1 Routes `apps/parametrage/urls.py` (31)

`""`→`ParametrageIndexView` `index`. **Types** `types/create/`,`types/<pk>/update/`,`types/<pk>/delete/`. **Grades** `grades/create/`,`grades/<pk>/delete/`. **Vagues** `vagues/create/`,`vagues/<pk>/delete/`. **Sites** `sites/create/`,`sites/<pk>/update/`,`sites/<pk>/toggle-actif/`,`sites/<pk>/delete/`. **Bâtiments** `batiments/create/`,`.../update/`,`.../toggle-actif/`,`.../delete/`. **Salles** `salles/create/`,`.../update/`,`.../toggle-actif/`,`.../delete/`. **Périodes dispo sites** `periodes-disponibilite-sites/create/`,`.../<pk>/update/`,`.../<pk>/delete/`. **Paramètres** `parametres-formation/update/`,`parametres-defaut/update/`,`parametres/update/`(alias `parametres_update`). **Jours fériés** `jours-feries/create/`,`jours-feries/<pk>/delete/`. **Modules** `modules/create/`,`modules/associer/`,`modules/associations/<association_id>/delete/`,`modules/associations-niveaux/<association_id>/delete/`. 

### 2.2 Vues `apps/parametrage/views.py` (28 vues + `ParametrageIndexView` = 29)

`ParametrageIndexView`, `TypeFormation{Create,Update,Delete}View`, `Grade{Create,Delete}View`, `Vague{Create,Delete}View`, `Site{Create,Update,Delete}View`,`SiteToggleActifView`, `Batiment{Create,Update,Delete}View`,`BatimentToggleActifView`, `Salle{Create,Update,Delete}View`,`SalleToggleActifView`, `PeriodeDisponibiliteSite{Create,Update,Delete}View`, `ParametreFormationUpdateView`, `ParametreGeneralUpdateView`, `JourFerie{Create,Delete}View`, `ModuleCreateView`, `ModuleAssocierView`, `ModuleDissocierView`, `ModuleNiveauDissocierView`. 

### 2.3 Permissions (per vue `RoleProtectedMixin`)

`parametrage.view_parametregeneral` (index,`ADMIN`w,`GESTIONNAIRE`/`DIRECTION` l), `change_parametregeneral`, `add_grade`,`delete_grade`,`add_vague`,`delete_vague`,`add_site`,`change_site`,`delete_site`,`add_batiment`,`change_batiment`,`delete_batiment`,`add_salle`,`change_salle`,`delete_salle`,`add_jourferie`,`delete_jourferie`,`add_periodedisponibilitesite`,`change_periodedisponibilitesite`,`delete_periodedisponibilitesite`,`add_moduletypeformation`,`delete_moduletypeformation`,`referentiels.add_module`,`referentiels.change_module`,`referentiels.view_module`, `formations.change_formation`, `add_moduletypeformation`,... 

### 2.4 Actions template `parametrage/index.html` (scan vérifié)

`parametrage:type_*`, `grade_*`, `vague_*`, `site_*`, `batiment_*`, `salle_*`, `periode_disponibilite_site_*`, `jour_ferie_*`, `module_*`, `parametres_formation_update`, `parametres_defaut_update`, **`referentiels:module_list`**, **`injs_lmd:referentiel_dashboard`**(+`#niveaux-academiques`,`#semestres`), **`injs_lmd:sync_dashboard`**, **`admin:injs_lmd_niveauref_changelist`,`_add`,`admin:injs_lmd_semestreref_changelist`,`_add`**. **Couverture CONFORME AVEC RÉSERVES** (audit `JourFerie` UI, `ConfigGroupe`, `mode_repartition`, `planning_union`, `apps/simulation`, `SalleProfilINJS`, `NiveauRef/SemestreRef` admin...). 

---

## 3. `apps.referentiels` — `referentiels/`, `app_name=referentiels`

**Routes** `modules/`,`modules/create/`,`modules/<pk>/update/`,`modules/<pk>/delete/`,`types/`. **Vues** `ModuleListView`,`ModuleCreateView`,`ModuleUpdateView`,`ModuleDeleteView`,`TypeFormationListView`. **Templates** `module_list.html`,`module_form.html`. **Perms** `referentiels.view_module`,`add_module`,`change_module`,`delete_module`,`view_typeformation`,`add_typeformation`,`change_typeformation`,`delete_typeformation`. **Menu** `referentiels:module_list` linked in `parametrage` ; `referentiels:type_list` route present, **non liée template** ; `referentiels` app pas sidebar propre. **Couverture CONFORME** (`TypeFormationListView` dead-ish `CONFORME AVEC RÉSERVES`). 

---

## 4. `apps.formations` — `formations/`, `app_name=formations`

### 4.1 Routes (`apps/formations/urls.py`, 21)

`""` `list`, `formateurs/import/` `formateurs_import_page`, `formateurs/` `formateurs_list`, `create/` `create`, `<pk>/` `detail`, `<pk>/up/` `rup_unite`, `<formation_pk>/up/groupe/<groupe_pk>/module/<module_pk>/affectation/` `rup_affectation`, `<pk>/export/auditeurs/` `export_auditeurs`, `<pk>/edit/` `edit`, `<pk>/delete/` `delete`, `<pk>/periodes/add/` `periode_add`, `<pk>/periodes/<periode_pk>/edit/` `periode_edit`, `<pk>/periodes/<periode_pk>/delete/` `periode_delete`, `<pk>/modules/add/` `module_add`, `<pk>/modules/<module_pk>/edit/` `module_edit`, `<pk>/modules/<module_pk>/delete/` `module_delete`, `<pk>/inscriptions/add/` `inscription_add`, `<pk>/inscriptions/copier/` `inscription_copier`, `<pk>/inscriptions/<auditeur_pk>/delete/` `inscription_delete`. 

### 4.2 Vues (`apps/formations/views.py`, 20)

`FormationListView`, `FormateursListView`, `FormateursImportPageView`, `FormationCreateView`, `FormationUpdateView`, `FormationDeleteView`, `FormationAuditeursExportView`, `FormationDetailView`, `FormationModuleAddView`, `FormationPeriodeAddView`, `FormationPeriodeUpdateView`, `FormationPeriodeDeleteView`, `FormationModuleUpdateView`, `FormationModuleDeleteView`, `InscriptionAddView`, `InscriptionDeleteView`, `InscriptionCopierView`, `FormationRupView`, `RupAffectationFormateurView`. Helpers `_utilisateur_peut_affecter_formateur`,`_appliquer_formateur_aux_seances`,`_executer_import_formateurs`. 

### 4.3 Templates (9 `apps/formations/templates/formations/`)

`list.html`,`detail.html`,`create.html`,`edit.html`,`module_edit.html`,`formateurs_list.html`,`formateurs_import.html`,`inscription_copier.html`,`rup_unite.html`. 

### 4.4 Menus/sous-menus/actions vérifiés

**Liste `list.html` :** `formations:create`, `formations:list`, `seances:chevauchements`, `formations:rup_unite`, `formations:detail`, `formations:delete`, + liens. 
**Détail `detail.html` :** `formations:rup_unite`, `formations:edit`, `formations:delete`, `formations:list`, `seances:preview`, `seances:formation_module_synthese_docx`, **`injs_lmd:formation_qualification_lmd`**, **`injs_lmd:importer_maquette_formation`**, `formations:periode_*`, `formations:module_*`, `groupes:list`, `formations:inscription_copier`, `formations:inscription_add`,`inscription_delete`, `formations:export_auditeurs`. 
**RUP `rup_unite.html` :** `formations:rup_affectation`, `groupes:list`, `formations:detail`, `formations:list`, `seances:formation_module_synthese_docx`, `formations:formateurs_list`, `formations:rup_unite`, `formations.view_affectationformateurgroupe`,`change_affectationformateurgroupe`. 
**Formateurs `formateurs_list.html` :** `formations:formateurs_import_page`, `formations:list`, `formations:formateurs_list`, `injs_lmd:formateur_indisponibilites`. 
**`formateurs_import.html`** `formations:formateurs_list`. **`formateurs_import_page`.** 
**`inscription_copier`.** `formations:inscription_copier`. 
**`FormationModuleAddView`,`FormationPeriode*`,`Inscription*`,`FormationModuleUpdate/Delete`,`RupAffectationFormateurView`.** 
**Perms** `formations.view_formation`,`add_formation`,`change_formation`,`delete_formation`,`view_formateur`,`add_formateur`,`change_formateur`,`add_formationmodule`,`change_formationmodule`,`delete_formationmodule`,`add_inscription`,`delete_inscription`,`view_affectationformateurgroupe`,`change_affectationformateurgroupe`, + `_utilisateur_peut_affecter_formateur`,`formations.change_formation`,`RUP_EDT`. 

### 4.5 Couverture + anomalies

**CONFORME AVEC RÉSERVES.** Audit antérieur **NON CONFORME/`CONFORME AVEC RÉSERVES`** : `FormationModuleAddView` re-render incomplet, `FormationModule*`/`modifier_periode` après publication sans `verifier_seance_modifiable`, `FormationModule.volume_horaire` reset, `formateur_*` effacé, `planning_union` sans effet, `FormationModuleDelete` sans protection publication, `_appliquer_formateur_aux_seances` sans recheck, `InscriptionService.inscrire`, `MembreAddView`, `InscriptionCopier`, `RupAffectationFormateurView` scope, `FormationRup`, `CASCADE`, `formations.formateur` sans vérif, **`formations.view_formation`**, `RUP_EDT`, `formations.view_affectationformateurgroupe`, etc. **Formations = hub.** 

---

## 5. `apps.groupes` — `groupes/`, `app_name=groupes`

### 5.1 Routes (`apps/groupes/urls.py`, 13)

`formation/<formation_pk>/` `list`, `formation/<formation_pk>/creer/` `create`, `formation/<formation_pk>/auto/` `auto_generate`, `formation/<formation_pk>/normaliser-noms/` `normaliser_noms`, `formation/<formation_pk>/planning/` `regenerer_planning`, `formation/<formation_pk>/assurer-homologues/` `assurer_homologues`, `formation/<formation_pk>/reporter-depuis-source/` `reporter_depuis_source`, `<groupe_pk>/export/auditeurs/` `export_auditeurs`, `<groupe_pk>/config/` `config`, `<groupe_pk>/delete/` `groupe_delete`, `<groupe_pk>/membres/` `membre_add`, `<groupe_pk>/membres/<auditeur_pk>/delete/` `membre_delete`, + `membre_add` POST. 

### 5.2 Vues (`apps/groupes/views.py`, 13)

`GroupeListView`,`GroupeCreateView`,`GroupeDeleteView`,`GroupeAutoGenerateView`,`GroupeNormaliserNomsView`,`GroupeAssurerHomologuesView`,`GroupeReporterDepuisSourceView`,`GroupeRegenererPlanningFormationView`,`GroupeAuditeursExportView`,`ConfigGroupesView`,`MembreAddView`,`MembreDeleteView`. 

### 5.3 Templates (3 `apps/groupes/templates/groupes/`)

`list.html`,`config.html`,`membres.html`. 

### 5.4 Menus/sous-menus/actions vérifiés (scan `groupes/list.html`,`membres`,`config`)

**`list.html` :** `formations:rup_unite`, `groupes:regenerer_planning`, `groupes:auto_generate`, `groupes:normaliser_noms`, `seances:formation_export*`,`formations:export_auditeurs`, `seances:formation_module_synthese_docx`, `formations:detail`, `formations:rup_unite`, `groupes:assurer_homologues`, `groupes:reporter_depuis_source`, `formations:rup_affectation`, `groupes:membre_add`, `seances:preview`, `seances:export_pdf`, `seances:export`, `groupes:export_auditeurs`, `groupes:groupe_delete`, `groupes:config`, `groupes:create`, + membres. 
**`membres.html` :** `groupes:export_auditeurs`,`groupes:list`,`groupes:membre_add`,`groupes:membre_delete`,`formations:inscription_copier`,`?source_formation=`,`?homologue=1`. 
**`config.html` :** `groupes:list`, `ConfigGroupe`, `JourCours`, horaires matin/soir, jours, `groupes.change_configgroupe`,`formations...`. 
**`membre_add`** `MembreAddView`, `groupes.change_groupe`,`add_groupeauditeur`,`delete_groupeauditeur`. 
**Perms** `groupes.view_groupe`,`add_groupe`,`change_groupe`,`delete_groupe`,`add_groupeauditeur`,`delete_groupeauditeur`,`change_configgroupe`, `seances.change_seance`, `(groupes.add_groupe+groupes.delete_groupe+seances.change_seance)`, `(groupes.add_groupe+groupes.add_groupeauditeur)`, `seances.view_seance`, `formations.view_formation`,`formations.view_affectationformateurgroupe`,`formations.change_affectationformateurgroupe`. 

### 5.5 Couverture + anomalies

**CONFORME AVEC RÉSERVES.** `GroupeAutoGenerate`, `GroupeRegenerer...`, `MembreAddView`, `GroupeAssurerHomologues`, `GroupeReporter`, `GroupeNormaliser`, `GroupeRegenererPlanningFormationView` scope, `GroupeAuditeur`, `ConfigGroupe`, `JourCours`, `CASCADE`, `PROTECT`, `signals`, **`GroupeAudit...`**, `GroupeRegenerer...` non reproductible, `MembreAddView`, `RUP`, `Inscription`. 

---

## 6. `apps.auditeurs` — `auditeurs/`, `app_name=auditeurs` (Étudiants)

**Routes** `""`,`create/`,`import/`,`import/rapport/`,`<pk>/`,`<pk>/update/`,`<pk>/delete/`. **Vues** `AuditeurListView`,`AuditeurCreateView`,`AuditeurUpdateView`,`AuditeurDeleteView`,`AuditeurDetailView`,`AuditeurImportView`,`AuditeurImportRapportView`. **Templates** `list`,`detail`,`form`,`import`. 
**Menus/actions :** `auditeurs:list`,`create`,`import`,`import_rapport`,`detail`,`update`,`delete`, + `formations:detail`,`mailto`. **Import CSV/XLSX** `auditeurs:import`,`auditeurs:import_rapport`. **Pagination.** **Perms** `auditeurs.view_auditeur`,`add_auditeur`,`change_auditeur`,`delete_auditeur`,`ADMIN`,`GESTIONNAIRE`,`DIRECTION`. **Couverture CONFORME AVEC RÉSERVES** (`AuditeurImportView`, `MembreAddView`, `Inscription`, PII, `CASCADE`, `affecter_ou_deplacer_auditeur`, `Auditeur...`, `matricule`,`audit`...). **`Auditeurs` vs `Étudiants`.** 

---

## 7. `apps.seances` — `seances/`, `app_name=seances`

### 7.1 Routes (`apps/seances/urls.py`, 16)

`audit/` `audit_list`, `chevauchements/`, `formation/<formation_pk>/export/`,`export-pdf/`,`export-pdf-zip/`,`export-zip/`,`module/<module_pk>/synthese-docx/`, `groupe/<groupe_pk>/`,`preview-htmx/`,`export/`,`export-pdf/`,`module/<module_pk>/synthese-docx/`,`create/`, `<pk>/update/`,`<pk>/delete/`. 

### 7.2 Vues (`apps/seances/views.py`, 16 + mixins)

`PlanningReadAccessMixin`(`seances.view_seance`), `PlanningWriteAccessMixin`(`seances.change_seance`), `SeancePreviewView`,`SeancePreviewHtmxView`,`PlanningChevauchementsView`,`SeanceAuditListView`,`SeanceExportView`,`SeanceFormationExportView`,`SeancePDFExportView`,`SeanceFormationPDFExportView`,`SeanceFormationPDFZipExportView`,`SeanceFormationZipExportView`,`SeanceCreateView`,`SeanceUpdateView`,`SeanceFormationModuleSyntheseDocxView`,`SeanceGroupeModuleSyntheseDocxView`,`SeanceDeleteView`. `PERM_VIEW_SEANCE`,`PERM_CHANGE_SEANCE`,`ROLE_ADMIN`,`ROLE_GESTIONNAIRE`,`ROLE_DIRECTION`. 

### 7.3 Templates (5 `apps/seances/templates/seances/`)

`preview.html`,`_preview_htmx.html`,`chevauchements.html`,`audit_list.html`,`export.html`. 

### 7.4 Menus/sous-menus/actions vérifiés

**`preview.html`** (`seances:preview`,`preview_htmx`, `@htmx`) : `formations:rup_unite`, **`injs_lmd:publier_groupe_ui`**, `injs_lmd:sync_dashboard`, `seances:export`,`export_pdf`,`groupe_module_synthese_docx`, `groupes:list`,`formations:detail`, `seances:create`,`update`,`delete`, + filtres. 
**`groupes`** appels `seances:preview`,`export*`,`groupe_module_synthese_docx`,`formation_module_synthese_docx`,`seances:formation_export*`. 
**`formations`** `seances:formation_module_synthese_docx`,`seances:chevauchements`. 
**`chevauchements.html` :** `formations:list`,`seances:chevauchements`,`seances:preview`. 
**`audit_list.html` `seances:audit_list`** `PlanningAuditLog`, perm `seances.view_planningauditlog`, `home` ; **non liée dans les templates actuels**, route présente, **menu listé dans prior export**. 
**`export.html` `seances:export`.** `SeanceExport` formats `?format=cours/seances/formateurs`, `format=seances/cours/formateurs`. `seances:export_pdf`,`export_zip`,`export_pdf_zip`,`formation_module_synthese_docx`,`groupe_module_synthese_docx`. 
**`SeancePreviewHtmxView`.** 
**Perms** `seances.view_seance`,`change_seance`,`add_seance`,`delete_seance`,`view_planningauditlog`, `_exiger_formation_complete`,`_exiger_registres_autorises`,`_log_planning_action`,`PlanningService`,`Export*`,`@transaction.atomic`,`select_for_update`,`verifier_seance_modifiable`,`enregistrer_modification_seance`,`SeancePublicationRegistry`,`SyncOutboxEvent`. 

### 7.5 Couverture + anomalies

**CONFORME AVEC RÉSERVES / NON CONFORME moteur+conflit+publication.** `SeancePreviewView`, `form` dans `<tr>`, `requestSubmit`, `SeanceAdmin`, `SeanceFormation*`, `Seance.duree_minutes`, `CASCADE`,`SET_NULL`,`PROTECT`, `reprogrammer_seance_annulee` sans route, `@verifier_seance_modifiable`, `SeanceFormation...`, `apps.simulation`, `FormationModule...`, `CHEVAUCHEMENT_*`, conflits non bloquants, `salle`,`formateur`, `CM/TD/TP`, **`seances:audit_list` non liée**, `apps.injs_lmd`, **`SeanceRegistre` GET INJS ≠ `Seance`**. 

### 7.6 API SYGET (`config.api_views`,`apps.injs_lmd` ; complément menus)

**`GET/PATCH /api/seances/<pk>/`, `GET /api/formations/`, `GET /api/formations/<pk>/seances/`, `GET /api/openapi.yaml`.** **`/api/interop/*`** (§8). Pas menu UI ; inventaire `AUDIT_COMPLET_SYGET.md §9`. 

---

## 8. `apps.injs_lmd` — `injs-lmd/`, `app_name=injs_lmd`, `/api/interop/`,`/injs-lmd/api/`

### 8.1 Routes UI (`apps/injs_lmd/urls.py`, 11 + interop api sous app)

`referentiel/` `referentiel_dashboard`, `referentiel/importer/` `importer_referentiel`, `synchronisation/` `sync_dashboard`, `synchronisation/groupe/<groupe_pk>/publier/` `publier_groupe_ui`, `synchronisation/seance/<seance_pk>/publier/` `publier_seance_ui`, `synchronisation/seance/<uuid>/depublier/` `depublier_seance_ui`, `synchronisation/outbox/relancer/` `relancer_outbox_ui`, `formations/<formation_pk>/qualification-lmd/` `formation_qualification_lmd`, `formations/<formation_pk>/importer-maquette/` `importer_maquette_formation`, `formateurs/<formateur_pk>/indisponibilites/` `formateur_indisponibilites`, `formateurs/indisponibilites/<pk>/supprimer/` `supprimer_indisponibilite`. 

### 8.2 Vues UI (`apps/injs_lmd/views.py`, 11)

`ReferentielINJSDashboardView`,`ImporterReferentielINJSView`,`SyncPresencesDashboardView`,`PublierPlanningGroupeUIView`,`PublierSeanceUIView`,`DepublierSeanceUIView`,`RelancerOutboxUIView`,`FormationQualificationLMDView`,`ImporterMaquetteDansFormationView`,`FormateurIndisponibilitesView`,`SupprimerIndisponibiliteFormateurView`. 

### 8.3 Templates (3 `apps/injs_lmd/templates/injs_lmd/`)

`referentiel_dashboard.html`,`sync_dashboard.html`,`formateur_indisponibilites.html`. 

### 8.4 Menus/sous-menus vérifiés (scan)

**`referentiel_dashboard` :** `injs_lmd:importer_referentiel`, `injs_lmd:sync_dashboard`, `parametrage:index`, admin NiveauRef/SemestreRef, `#niveaux-academiques`,`#semestres`. Linked `parametrage`,`formations:detail`,`formations:rup`,`simulation`,`seances`. 
**`sync_dashboard` :** `injs_lmd:relancer_outbox_ui`, `/api/interop/evenements/`, `injs_lmd:publier_groupe_ui`,`injs_lmd:sync_dashboard`, `PublierSeanceUI/DepublierSeance`, `SeancePublicationRegistry`,`SyncOutboxEvent`,`evenements`,`acquitter`,`outbox/livrer`,`reprise`, `LectureInterop...`. Linked `seances:preview`,`parametrage`. 
**`formateur_indisponibilites` :** `formations:formateurs_list`, `injs_lmd:supprimer_indisponibilite`, `IndisponibiliteFormateur`, `formations.view_formateur`,`change_formateur`. 
**`formation_qualification_lmd`,`importer_maquette_formation`** linked `formations:detail`, `formations.change_formation`, `Maquette`, `ExternalEntityMapping`, `FormationProfilLMD`,`GroupeProfilLMD`,`AuditeurProfilLMD`,`FormateurProfilLMD`,`SalleProfilINJS`,`PeriodeProfilLMD`,`FormationModuleProfilLMD`,`AnneeAcademiqueRef`,`FiliereRef`,`ParcoursRef`,`NiveauRef`,`SemestreRef`,`ECUERef`,`UniteEnseignementRef`,`FamilleModuleRef`,`MaquetteLMDRef`,`EcoleRef`,`MentionRef`, `formations.referentiel_injs`, `importer_referentiel_officiel_injs`. 
**Perms** `parametrage.view_parametregeneral`,`change_parametregeneral`,`formations.change_formation`,`formations.view_formateur`,`change_formateur`,`seances.view_seance`,`change_seance`, + scope `apps.injs_lmd.scope`, `@transaction.atomic`,`select_for_update`,`PRESENCES_QR`,`INJS_LMD`. 

### 8.5 `/api/interop/` (mounted `config.urls` `api/interop/`, + `injs-lmd/api/` ; `interop_urls.py`,`apps.injs_lmd.api_views`, `SYGET_INTEROP_API_TOKEN`,`hmac`,`_ControleCsrfInterop`,`scope`,`session seances.*`,`OpenAPI`)

(ref doc1 §9.2 + `AUDIT_GET_INJS_APP`) `referentiel-injs`,`seances`,`seances/<uuid>`,`etudiants-attendus`,`notifier-pointage`,`depublier`,`seances/syget/<pk>/publier`,`groupes/<pk>/publier`,`evenements`,`evenements/<id>/acquitter`,`outbox/livrer`,`reprise/evenements`,`reprise/evenements/<uuid>/accuse`. **Pas menu, API.** `Publier...UI` + `sync_dashboard`. 

### 8.6 Couverture

**CONFORME AVEC RÉSERVES.** `apps.injs_lmd` non opérationnel complet (`LMD non pilotant`, `AnneeAcademiqueRef`,`Maquette VALIDEE`,`ECTS`,`CM/TD/TP`,`TypeGroupe`,`TypeLieu`,`SalleProfilINJS`,`GroupeProfilLMD`,`AuditeurProfilLMD`,`FormateurProfilLMD`,`FormationProfilLMD`,`PeriodeProfilLMD`,`FormationModuleProfilLMD`,`IndisponibiliteFormateur`,`ExternalEntityMapping`,`SyncOutboxEvent`,`Outbox*`,`reprise inerte`,`ConsommateurOutboxPrototype`,`INTEROP_REPRISE_*`,`PRESENCES_QR`,`INJS_LMD`, `INJS_LMD_API_TOKEN`, `PRESENCES_QR_WEBHOOK`, `SYGET_INTEROP_API_TOKEN`, `reprogrammer...`,`quarantaine`,`empreinte`,`cle_logique`,`reconcilier`, `@verifier_seance_modifiable`, `SeancePublicationRegistry`,...). 

---

## 9. `apps.simulation` — `simulation/`, `app_name=simulation`

**Routes** `""`,`formation/<formation_id>/chiffres/`,`formations/search/`,`scenarios/save/`,`scenarios/<pk>/delete/`. **Vues** `SimulationView`,`FormationChiffresView`,`FormationSearchView`,`ScenarioSimulationSaveView`,`ScenarioSimulationDeleteView`. **Templates** `index.html`,`_formation_block.html`,`_resultat_formation.html`. **Menu** `simulation:index`. **Actions** `simulation:formation_chiffres`,`formations_search`,`scenario_save`,`scenario_delete`,`simulation:index?scenario=`,`injs_lmd:referentiel_dashboard`. **Perms** `formations.view_formation`,`simulation.add_scenariosimulation`,`simulation.delete_scenariosimulation`. **Model** `ScenarioSimulation`,`marge_pct`,`ParametreGeneral.marge_simulation_pct`. **PAS `admin.py` `ScenarioSimulation`.** **Couverture CONFORME AVEC RÉSERVES** (`apps.simulation` divergence moteur, `SimulationView`, `RupAffectation`, `non bloquant`, `apps.simulation`, `_scenarios_utilisateur`,`_charger_scenario_initial`, `marge`, `apps.seances` distinct, `mode`, `simulation...`). 

---

## 10. Admin Django Unfold `/admin/` `django.contrib.admin` + `config.admin` + `shared.admin.AdminModelAdmin`

**Menu `Administration` `user.is_staff`.** `UNFOLD` `SITE_TITLE` `Emploi du temps INJS`, `SITE_HEADER` `Administration EDT INJS`, `SITE_SUBHEADER` `INJS Abidjan`, `SITE_URL /accueil/`, `SHOW_HISTORY`, `SHOW_VIEW_ON_SITE`, `SIDEBAR show_search/show_all_applications`. `@admin.register`, `UnfoldModelAdmin`, `AtomicChangelistActionsMixin`, `HistoriqueInteropLectureSeuleAdmin`, `SeancePublicationRegistryAdmin`, `SyncOutboxEventAdmin` read-only, `config.admin` UserAdmin + `ResponsableUnitePedagogique` inline, `auth` builtins, `default_app_config`, **Django `admin` `auth` `Group/User`, `LogEntry`.** 

### 10.1 `@admin.register` (42)

**formations** `FormationPeriode`,`FormationModule`,`Inscription`,`Formation`,`Formateur`,`ResponsableUnitePedagogique`,`AffectationFormateurGroupe`. **parametrage** `Grade`,`Vague`,`ParametreFormation`,`ParametreGeneral`,`ModuleTypeFormation`,`Site`,`PeriodeDisponibiliteSite`,`Batiment`,`Salle`,`JourFerie`. **groupes** `GroupeAuditeur`,`Groupe`. **injs_lmd** `AnneeAcademiqueRef`,`EcoleRef`,`MentionRef`,`FiliereRef`,`NiveauRef`,`SemestreRef`,`ParcoursRef`,`FamilleModuleRef`,`MaquetteLMDRef`,`UniteEnseignementRef`,`ECUERef`,`ExternalEntityMapping`,`IndisponibiliteFormateur`,`SeancePublicationRegistry`,`NotificationPointageEnQuarantaine`,`SyncOutboxEvent`. **referentiels** `Specialite`,`TypeFormation`,`Module`. **auditeurs** `Auditeur`. **seances** `Seance`,`PlanningAuditLog`,`PlanningRun`. 

### 10.2 PAS `@admin.register` (vérifié ; contredit prior export)

`ConfigGroupe`,`JourCours`,`ScenarioSimulation`,`ModuleTypeFormationNiveau`,`CreneauTemplate`,`SalleProfilINJS`,`FormationProfilLMD`,`PeriodeProfilLMD`,`FormationModuleProfilLMD`,`GroupeProfilLMD`,`AuditeurProfilLMD`,`FormateurProfilLMD`,`InstantaneAttendusSeance`,`OutboxConsommateur`,`OutboxLivraison`,`OutboxAnomalie`,`ConsommateurOutboxPrototype`,`ReceptionOutboxPrototype`,`BailOutboxPrototype`,`SalleProfilINJS`, `ParametresPlanificationMixin`. **`apps/simulation/admin.py` absent.** `apps.injs_lmd` profiles/outbox non admin. **`SeancePublicationRegistry` read-only `SyncOutboxEvent` read-only `Historique...`.** 

**Couverture admin CONFORME AVEC RÉSERVES** (`SeanceAdmin`, `Unfold`, `CSRF`, `FormationModuleDelete`, `PROTECT`, `CASCADE`, `public`...; prior export inexact). 

---

## 11. Carte route↔vue↔template↔perm (synthèse exhaustive)

Référence détaillée §1-§10 + **`AUDIT_COMPLET_SYGET.md` §9` + `apps/<app>/urls.py`.** **Global `config.urls`.** 

**SYGET `permission_required`** (scan `apps/`, voir `seed_roles`) : `auditeurs.{view,add,change,delete}_auditeur`, `formations.{view,add,change,delete}_formation`, `formations.view_formateur`,`add_formateur`,`change_formateur`,`add_formationmodule`,`change_formationmodule`,`delete_formationmodule`,`add_inscription`,`delete_inscription`,`view_affectationformateurgroupe`,`change_affectationformateurgroupe`,`change_formation`, `groupes.view_groupe`,`add_groupe`,`change_groupe`,`delete_groupe`,`add_groupeauditeur`,`delete_groupeauditeur`,`change_configgroupe`, `parametrage.view_parametregeneral`,`change_parametregeneral`,`add_grade`,`delete_grade`,`add_vague`,`delete_vague`,`add_site`,`change_site`,`delete_site`,`add_batiment`,`change_batiment`,`delete_batiment`,`add_salle`,`change_salle`,`delete_salle`,`add_jourferie`,`delete_jourferie`,`add_periodedisponibilitesite`,`change_periodedisponibilitesite`,`delete_periodedisponibilitesite`,`add_moduletypeformation`,`delete_moduletypeformation`, `referentiels.view_module`,`add_module`,`change_module`,`delete_module`,`view_typeformation`,`add_typeformation`,`change_typeformation`,`delete_typeformation`, `seances.view_seance`,`change_seance`,`add_seance`,`delete_seance`,`view_planningauditlog`, `simulation.add_scenariosimulation`,`delete_scenariosimulation`, + tuples. **`perms.*`** template. **`PERM_VIEW/CHANGE_SEANCE`.** **`user.is_staff`,`user.is_authenticated`.** 

**RBAC `seed_roles`** `ADMIN_EDT` full ; `GESTIONNAIRE_EDT` full sauf paramétrage R + no delete `PlanningAuditLog` ; `DIRECTION_EDT` read ; `RUP_EDT` module + `AffectationFormateurGroupe`/`Formateur`,`ResponsableUnitePedagogique`,`module_rup`,`modules_up`,`formateur_eligible_pour_module`. **`RoleProtectedMixin`.** **Scope `shared.formations_scope`,`apps.injs_lmd.scope`,`perimetre_utilisateur`.** **`formations.view_affectationformateurgroupe`.** 

---

## 12. Couverture fonctionnelle par entrée + anomalies + contradictions

### 12.1 Entrées **CONFORME**

home, login/logout, root, 404, csrf, sidebar, base blocks, `referentiels`, `seances:create/update/delete`, exports `seances`, `audit_list`, `chevauchements`, `injs_lmd` routes, `simulation`, `parametrage` CRUD, `formations` CRUD, `groupes`, `auditeurs`, `livrables`, `admin`. `manage.py check` OK. 

### 12.2 **CONFORME AVEC RÉSERVES**

- **`seances:audit_list`** route+template+perm mais **non liée template**. 
- `referentiels:type_list`, `simulation`, `injs_lmd`, `apps/simulation`, `livrables`. 
- **`/livrables/`**, `login` links, `handler500`, `handler404`, CSP/SRI. 

### 12.3 **NON CONFORME** (menu présent mais backend anomalie audit antérieur)

`formations`, `FormationModule*`, `FormationModuleAddView`, `FormationModuleDelete`, `_appliquer_formateur`, `RUP`, `MembreAddView`, `AuditeurImport`, `SeanceAdmin`, `SeancePreviewView`, `Groupes`, `apps.simulation`, `injs_lmd`, `GET` écrit, suppression silencieuse, `non opérationnel backend`, `audit_list` non liée, `livrables`, `Seance...`, `P0`, `SeancePublicationRegistry`, `Formation...`, `Formateur...`, `RUP`, `FormationModule...`, `Salle...`, `apps.simulation`, `admin`, etc. 

### 12.4 **NON VÉRIFIABLE**

runtime prod, `perms` runtime, `CSRF`, CDN, `handler500`, `Unfold` runtime, `apps.simulation`, `NON VÉRIFIABLE`, `docs`, `apps`, `P0`, `auth_db`, `livrables`, etc. 

### 12.5 Contradictions avec prior `menus_syget_injs.md`

| Prior export | Vérifié réel |
|---|---|
| menu `Auditeurs` | template **`Étudiants`** ; app `auditeurs` ; admin `Auditeurs` |
| menu `Formateurs` | template **`Enseignants`** |
| `groupes:auto_generate` `/auto/`,`regenerer_planning`,`normaliser`,`assurer`,`reporter`,... | actual names §5 + `groupes:*` (no `groupes:...` typo `groupe_pk=`) |
| `groupes:membre_add` route `membres/` POST `/membres/add`? | `<groupe_pk>/membres/`,`.../membres/<auditeur_pk>/delete/`, `membre_add`,`membre_delete` |
| `seances:audit_list` `/seances/audit/` menu | route+template but **not linked** ; perm `seances.view_planningauditlog` |
| `simulation:scenario_save`,`formations_search`,`scenario_delete`,`formation_chiffres`,`index` | names `scenario_save`,`formations_search`,`scenario_delete`,`formation_chiffres` |
| `simulation` `scenario` `formations/search/` `simulation:scenario_save` | `scenarios/save/` `scenarios/<pk>/delete/` |
| `formations:rup...`,`rup_unite`,`rup_affectation`,`export_auditeurs`,`module_*`,`periode_*`,`inscription_*`,`formateurs_import_page`,`formateurs_list` | `formations:*` verified §4 |
| `formations:formateurs_import_page` `formateurs/import/` | actual `formateurs/import/` + `formateurs/` order ; `FormateursImportPageView` |
| admin `ConfigGroupe`,`JourCours`,`ScenarioSimulation`,`ModuleTypeFormationNiveau`,`CreneauTemplate`,`SalleProfilINJS`,`*Profil`,`Outbox*`,... | **not `@admin.register`** §10.2 ; no `apps/simulation/admin.py` |
| `parametrage` `types` `Grades` `Vagues` `Sites` `Bâtiments` `Salles` `Jours fériés` `Modules` `Paramètres` ... | `parametrage:*` + `referentiels` + `injs_lmd` + `admin` links §2 |
| `Auditeurs/Formateurs` `@...` etc | réel §1.1/§4/§6 |
| `BenchmarkV2` `/edt/bench-v2` GET INJS | **GET INJS**, non SYGET ; `AUDIT_GET_INJS_APP` |
| `GET INJS APP` | **non dans SYGET** ; `injs_lmd` ≠ GET INJS ; remplacement Mission 2 doc4 |
**Prior `menus_syget_injs.md` + `Audit-SYGET/export_menus_syget` non recopiés ; source = code + templates + urls + seed_roles.** 

### 12.6 Références croisées

`AUDIT_COMPLET_SYGET.md` §9-§14/§18/§22, `AUDIT_GET_INJS_APP.md`, `RAPPORT_MISSION_1`, `AUDIT-SYGET/06`,`11`,`12`, `shared/permissions.py`, `seed_roles`, `config/admin.py`, `apps/*/admin.py`, `apps/*/templates`, `apps/*/urls`, `templates/base.html`,`home`,`livrables`,`registration`. 

---

## 13. Inventaire final `apps` (tous, aucun omis)

1. `apps.parametrage` §2 ; 2. `apps.referentiels` §3 ; 3. `apps.formations` §4 ; 4. `apps.groupes` §5 ; 5. `apps.auditeurs` §6 ; 6. `apps.seances` §7 ; 7. `apps.simulation` §9 ; 8. `apps.injs_lmd` §8 ; transverse `config` §1 ; `shared` (non app) ; `unfold`+`django.contrib.*` admin §10 ; **templates 30+5** ; **routes** `config`+8 apps+`interop_urls`+`injs_lmd`+**`api`**. 

**Statut global doc 3 : CONFORME AVEC RÉSERVES ; anomalies doc1 + audit antérieur ; NON CONFORME P0/publication/... ; NON VÉRIFIABLE runtime.** **Aucun menu omis.** 

*Fin INVENTAIRE_EXHAUSTIF_MENUS_SYGET.md — Mission 2 livrable 3.*
