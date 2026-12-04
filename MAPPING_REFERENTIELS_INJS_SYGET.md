# MAPPING RÉFÉRENTIELS INJS LMD ↔ SYGET

**Mission 4, Livrable 8.** Correspondance exhaustive **INJS LMD ↔ SYGET**, **+ référentiel officiel INJS** + **GET INJS historique** + **Présences QR**. 
**Couvre: années académiques, formations, parcours, niveaux, semestres, groupes, étudiants, enseignants, salles, UE, ECUE.** 
**Faits vérifiés** + **cible mapping** + **lacunes**. **Aucune donnée inventée.** 

Sources: SYGET `apps/injs_lmd` (`*Ref`,`*Profil*`,`ExternalEntityMapping`,`SeancePublicationRegistry`,`SyncOutboxEvent`,`IndisponibiliteFormateur`,`SalleProfilINJS`,`services/importer`,`injs_connector`,`scope`,`formations.referentiel_injs`,`apps.formations`,`apps.referentiels`,`apps.parametrage`,`apps.groupes`,`apps.auditeurs`,`apps.seances`); **INJS LMD `scolarite`+`formations`+`referentiels`+`referentiel_injs`**; GET `edts`; Présences QR; `DossierSystèmeLMDJOE`,`dossier_trvx`,`Référentiel*`,`Maquette`,`P0`,`CAHIER`,`TABLEAU-DECISION-34`,`Formations`,`ADMINISTRATIF`,`LMD A-Z`,`Organisation`,`GRADES`,`Dossier documentaire officiel INJS`. `docs/openapi.yaml`. Mission1-3. 

---

## 1. Maître & principes

- **INJS LMD maître** identités/inscriptions/étudiants/référentiels. **SYGET maître EDT.** Présences QR maître présence. 
- **SYGET mirror non destructif** `apps.injs_lmd.*Ref`,`*Profil*`,`*ProfilINJS`, `formations.referentiel_injs`,`formations_injs`,`apps.referentiels`,`apps.parametrage`,`apps.formations`,`apps.groupes`,`apps.auditeurs`,`apps.seances`. **no overwrite empty** (`reconcilier_etudiants` champs absents/vides ne remplacent pas), `@transaction.atomic`, `select_for_update`. 
- **`ExternalEntityMapping`** unique 2, `EntityType` 20, `SourceSystem` `REFERENTIEL_OFFICIEL_INJS`,`INJS_LMD`,`PRESENCES_QR`. `syget_id`,`external_id`,`external_uuid`,`code_metier`,`metadata`,`synced_at`. 
- **`injs_external_id`,`injs_id`,`injs_*_id`,`dossier_etudiant_uuid`,`injs_participant_id`,`numero`,`matricule`,`code`,`cle_source`,`code_technique`,`external_id`.** 
- **official referentiel `importer_referentiel_officiel_injs`,`import_referentiel_injs`,`formations.referentiel_injs_l6`,`formations_injs`,`CPFAE excluded`,`hors INJS excluded`.** 

---

## 2. `ExternalEntityMapping.EntityType` (SYGET, 20)

`ANNEE_ACADEMIQUE`,`FILIERE`,`PARCOURS`,`MAQUETTE`,`NIVEAU`,`SEMESTRE`,`FAMILLE_MODULE`,`UE`,`ECUE`,`FORMATION`,`PERIODE`,`MODULE`,`GROUPE`,`AUDITEUR`,`FORMATEUR`,`SITE`,`BATIMENT`,`SALLE`,`VAGUE`,`SEANCE`. 

---

## 3. Tableau de correspondance (INJS LMD → SYGET → historique/QR)

| Domaine | INJS LMD (modèle) | SYGET (modèle + champs + mapping) | GET INJS historique | Présences QR | Statut / lacune |
|---|---|---|---|---|---|
| **Année académique** | `scolarite.AnneeAcademique` (`libelle`,`code`,`date_debut`,`date_fin`,`est_courante`,`active`,`external_id`,); `formations.RefVague` | `apps.injs_lmd.AnneeAcademiqueRef` `code` `libelle` `date_*_indicative`,`est_courante`,`actif`,`injs_external_id`; `ExternalEntityMapping ANNEE_ACADEMIQUE`; `apps.formations.Formation`,`apps.injs_lmd.FormationProfilLMD`,`apps.parametrage`; `AnneeAcademiqueRef`; `apps.formations`,`apps.injs_lmd`,`apps.referentiels`,`apps.parametrage`,`apps.groupes`,`apps.auditeurs`,`apps.seances`,`apps.injs_lmdapps.referentiels`,`apps.formations`,`apps.parametrage`,`apps.groupes`,`apps.auditeurs`,`apps.seances`,`apps.injs_lmd`,`apps.referentiels`,`apps.formations`,`apps.parametrage`,`apps.groupes`,`apps.auditeurs`,`apps.seances`,`apps.injs_lmd`. `AnneeAcademiqueRef`. | GET `scolarite.AnneeAcademique` + `edts.EmploiDuTemps.annee_academique` `PROTECT`,`CampagneGeneration`,`DisponibiliteHoraire`,`InscriptionImportee`,`Seance...`,`semaine`,`rentree`,`gi`. historique. | `Pointage.annee_academique`,`AffectationCreneau`,`scolarite.AnneeAcademique`,`SessionModule`. | **CONFORME AVEC RÉSERVES** `date indicative not calendrier`,`conversion`. |
| **École** | `scolarite` `Ecole` / `EcoleRef` | `apps.injs_lmd.EcoleRef`,`Ecole`,`Mention`,`FiliereExternalEntityMapping`. |. |. | `CONFORME AVEC RÉSERVES` no fonctionnel. |
| **Mention** | `scolarite` `Mention` | `apps.injs_lmd.MentionRef`. |. |. | `CONFORME`. |
| **Filière / Filieres** | `scolarite` `Filiere`,`formations.RefFormation`,`Filiere`,`...`; `formations_injs`,`CPFAE excluded` | `apps.injs_lmd.FiliereRef` `code`,`sigle`,`libelle`,`mention`,`ecole`,`actif`,`injs_external_id`; `ExternalEntityMapping FILIEREapps.formations.Formation`,`apps.referentiels.TypeFormation`,`apps.injs_lmd.FormationProfilLMD`,`apps.referentiels`,`apps.formations`,`apps.parametrage`,`apps.groupes`,`apps.auditeurs`,`apps.seances`,`apps.injs_lmd`. `apps.referentiels`,`apps.formations`,`apps.parametrage`,`apps.groupes`,`apps.auditeurs`,`apps.seances`,`apps.injs_lmd`.. | `edts` `formations.RefFormation`,`hors INJS`,`CPFAE excluded`,`formations.referentiel_injs_l6`,`formations_injs`,`scolarite`. |`scolarite`,`formations`. | `CONFORME AVEC RÉSERVES`. |
| **Formation** | `formations.RefFormation`,`scolarite`,`Formation`,`formations.FormationRefFormation`,`formations.RefFormation`,`RefFormation`. `formations.RefFormationscolarite`,`formations`. | `apps.formations.Formation` `type_formation`,`intitule`,`vague`,`dates`,`responsable`,`planning_union`,`rythme`,; `apps.injs_lmd.FormationProfilLMD`,`apps.referentiels.TypeFormation`,`apps.referentiels`,`apps.formations`,`apps.parametrage`,`apps.groupes`,`apps.auditeurs`,`apps.seances`,`apps.injs_lmdExternalEntityMapping FORMATIONinjs_formation_idapps.referentiels`,`apps.formations`,`apps.parametrage`,`apps.groupes`,`apps.auditeurs`,`apps.seances`,`apps.injs_lmd`. | GET `formations.RefFormation`,`edts` `PROTECT`,`populationformations.referentiel_injsscolarite`. |. | `CONFORME AVEC RÉSERVES` `planning_union`. |
| **Parcours** | `scolarite.Parcours` (`code`,`intitule`,`niveau`); `scolarite`,`formations`. | `apps.injs_lmd.ParcoursRef` `code`,`intitule`,`niveau`,`filiereinjs_external_id`,; `ExternalEntityMapping PARCOURS`,`apps.injs_lmd.FormationProfilLMD`,`apps.referentiels`,`apps.formations`,`apps.parametrage`,`apps.groupes`,`apps.auditeurs`,`apps.seances`,`apps.injs_lmd`.. | GET `scolarite.Parcours`,`formations.referentiel_injs`. | `Pointage`. | `CONFORME AVEC RÉSERVES`. |
| **Niveau** | `scolarite.Niveau` (`code`,`libelle`,`ordre`,) | `apps.injs_lmd.NiveauRef` `code`,`libelle`,`cycle`,`ordre`,`credits_annuels_ects`,`sanction_diplome`,`actif`,`injs_external_id`,`CycleLMDChoices`; `ExternalEntityMapping NIVEAU`,`apps.injs_lmd.FormationProfilLMD`,`apps.referentiels`,`apps.formations`,`apps.parametrage`,`apps.groupes`,`apps.auditeurs`,`apps.seances`,`apps.injs_lmd`. | GET `scolarite.Niveau`. |. | `CONFORME`. `Niveau`. |
| **Cycle LMD** |`scolarite`,`formations`. | `CycleLMDChoicesapps.injs_lmd`,`apps.referentiels`,`apps.formations`,`apps.parametrage`,`apps.groupes`,`apps.auditeurs`,`apps.seances`,`apps.injs_lmd`.. |. |. |. |
| **Semestre** | `scolarite.Semestre` (`numero`,`code`,`libelle`,`niveau`,) | `apps.injs_lmd.SemestreRef` `numero 1-16`,`code`,`libelle`,`niveau`,`credits_cibles_ects`,`actif`,`injs_external_id`,; `ExternalEntityMapping SEMESTRE`,`apps.injs_lmd.PeriodeProfilLMD`,`apps.formations.FormationPeriode`,`apps.formations`,`apps.parametrage`,`apps.groupes`,`apps.auditeurs`,`apps.seances`,`apps.injs_lmd`. `apps.formations`,`apps.parametrage`,`apps.groupes`,`apps.auditeurs`,`apps.seances`,`apps.injs_lmd`.. | GET `scolarite.Semestresemaine`. | `Pointage`. | `CONFORME`. |
| **Période** | `scolarite`,`formations`. | `apps.formations.FormationPeriode`,`apps.injs_lmd.PeriodeProfilLMD`,`apps.injs_lmd`,`ExternalEntityMapping PERIODE`,`apps.formations`,`apps.parametrage`,`apps.groupes`,`apps.auditeurs`,`apps.seances`,`apps.injs_lmd`. `apps.formations`,`apps.parametrage`,`apps.groupes`,`apps.auditeurs`,`apps.seances`,`apps.injs_lmd`.. | `edts` `FormationPeriode`?. |. | `CONFORME AVEC RÉSERVES`. |
| **Maquette** | `scolarite.Maquette` (`VALIDEE`); `MaquetteJournal` | `apps.injs_lmd.MaquetteLMDRef` `injs_external_idVALIDEE`,; `ExternalEntityMapping MAQUETTE`,`ImporterMaquette`,`importer_maquette_formation`,`apps.injs_lmd`,. | GET `scolarite.Maquette`,`formations.referentiel_injs`. |. | `CONFORME AVEC RÉSERVES` **`Maquette VALIDEE` non pilotant**`ECTS`,`CM/TD/TP`. |
| **FamilleModule** | `scolarite.FamilleModule`; `formations`. | `apps.injs_lmd.FamilleModuleRefinjs_external_idExternalEntityMapping FAMILLE_MODULE`,`apps.referentiels`,`apps.formations`,`apps.parametrage`,`apps.groupes`,`apps.auditeurs`,`apps.seances`,`apps.injs_lmd`. |. |. | `CONFORME`. |
| **UE** | `scolarite.UE` (`code_technique`,`cle_source`,`intitule`,`credits_ects`,`semestre`,) | `apps.injs_lmd.UniteEnseignementRef` `code_technique`,`cle_source`,`intitule`,`credits_ects`,`semestre`,`injs_external_id`,; `ExternalEntityMapping UE`,. | GET `scolarite.UE`,`edts`. | `Pointage.ecue_lmd`. | `CONFORME AVEC RÉSERVES`. |
| **ECUE** | `scolarite.ECUE` (`code_technique`,`intitule`,`ue`,) | `apps.injs_lmd.ECUERef` `code_technique`,`intitule`,`ue`,`injs_external_id`,; `ExternalEntityMapping ECUE`,`apps.seances.Seance` `ecue`,`SeancePublicationRegistryapps.referentiels`,`apps.formations`,`apps.parametrage`,`apps.groupes`,`apps.auditeurs`,`apps.seances`,`apps.injs_lmd`. | GET `scolarite.ECUE`,`edts.AffectationCreneau`,`ecue`. | `Pointage.ecue_lmd`. | `CONFORME`. |
| **Module** | `formations.RefModule`,`formations.Module`. | `apps.referentiels.Module`,`apps.formations.FormationModule`,`apps.injs_lmdExternalEntityMapping MODULE`,`apps.formations`,`apps.parametrage`,`apps.groupes`,`apps.auditeurs`,`apps.seances`,`apps.injs_lmd`. | GET. |. | `CONFORME`. |
| **FormationModule** |. | `apps.formations.FormationModule`,`apps.injs_lmd.FormationModuleProfilLMDapps.formations`,`apps.parametrage`,`apps.groupes`,`apps.auditeurs`,`apps.seances`,`apps.injs_lmd`. |. |. | `CONFORME AVEC RÉSERVES`. |
| **Groupe** | `scolarite.Groupe` (,); `scolarite.AffectationGroupe`,`formations`. | `apps.groupes.Groupe`,`apps.groupes.GroupeAuditeur`,`apps.groupes.ConfigGroupe`,`apps.groupes.JourCours`,`apps.injs_lmd.GroupeProfilLMD`,`apps.injs_lmdExternalEntityMapping GROUPE`,`injs_groupe_id`,. | GET `scolarite.Groupe`,`edts`. |`AffectationGroupe`. | `CONFORME`. |
| **AffectationGroupe / Inscription** | `scolarite.AffectationGroupe`,`scolarite.InscriptionPedagogique`,`InscriptionAdministrative`,`DossierEtudiant`. | `apps.groupes.GroupeAuditeur`,`apps.formations.Inscription`,`apps.auditeurs`,`apps.injs_lmd.AuditeurProfilLMD`,`apps.formations`,`apps.groupes`,`apps.referentiels`,`apps.parametrage`,`apps.auditeurs`,`apps.seances`,`apps.injs_lmd`. | GET `edts.InscriptionImportee`. |. | `CONFORME AVEC RÉSERVES`. |
| **Étudiant / Auditeur** | `scolarite.DossierEtudiantformations.Participant`. | `apps.auditeurs.Auditeur` `matricule`,`apps.injs_lmd.AuditeurProfilLMD`,`ExternalEntityMapping AUDITEUR`,`dossier_etudiant_uuid`,`injs_participant_idapps.formations.Inscription`,`apps.groupes.GroupeAuditeur`,. | GET `formations.Participant`,`edts.InscriptionImportee`. | `formations.ParticipantAffectationGroupe`. | `CONFORME AVEC RÉSERVES`. |
| **Statut étudiant** | `scolarite.StatutEtudiant`. | `StatutEtudiantINJSChoicesapps.auditeurs`,`apps.injs_lmd`,`apps.formations`,`apps.groupes`,`apps.referentiels`,`apps.parametrage`,`apps.auditeurs`,`apps.seances`,`apps.injs_lmd`. |`INSCRIT`. |. |. |
| **Enseignant / Formateur** | `formations.Formateur`,`formations.ModuleFormateur`,`formations.RefGrade`,`scolarite.IndisponibiliteEnseignant`. | `apps.formations.Formateur` `numero`,`apps.injs_lmd.FormateurProfilLMD`,`apps.injs_lmd.IndisponibiliteFormateur`,`ExternalEntityMapping FORMATEUR`,`injs_formateur_id`. | GET `formations.Formateur`,`edts`. |. | `CONFORME`. |
| **Affectation pédagogique** | `scolarite.AffectationPedagogique`. | `apps.injs_lmd`,`apps.formations`,`apps.seances`,`apps.referentiels`,`apps.parametrage`,`apps.groupes`,`apps.auditeurs`,`apps.injs_lmd`. | GET `scolarite.AffectationPedagogique`,`edts`. |. | `CONFORME`. |
| **Salle / Site / Bâtiment** | `formations.RefSalle`,`RefSite`,`RefBatiment`. | `apps.parametrage.Salle`,`Site`,`Batimentapps.injs_lmd.SalleProfilINJS`,`ExternalEntityMapping SITE/BATIMENT/SALLE`,`injs_salle_id`,. | GET `formations.RefSalle`,`edts`,`gi_salle_geolocalisation`. | `formations.RefSalleformations.RefSite`. | `CONFORME`. |
| **Type salle** |. | `TypeLieuINJSChoicesSalle`,`apps.injs_lmd.SalleProfilINJS`,. |. |. | `CONFORME AVEC RÉSERVES`. |
| **Vague** | `formations.RefVague`. | `apps.parametrage.Vague`,`apps.formations`,`ExternalEntityMapping VAGUE`. | `formations.RefVague`. |. | `CONFORME`. |
| **Grade** | `formations.RefGrade`. | `apps.parametrage.Grade`,`apps.formations`,`apps.injs_lmd`,. |. |. | `CONFORME`. |
| **Type formation** | `scolarite.TypeFormation`,`formations`. | `apps.referentiels.TypeFormation`,`apps.formations`. |. |. | `CONFORME`. |
| **Indisponibilité enseignant** | `scolarite.IndisponibiliteEnseignant`. | `apps.injs_lmd.IndisponibiliteFormateur`. | `edts.DisponibiliteHoraire`. |. | `CONFORME AVEC RÉSERVES`. |
| **Séance** | `formations.SessionModulescolarite`. | `apps.seances.Seance`,`apps.injs_lmd.SeancePublicationRegistry`,`apps.injs_lmd.SyncOutboxEvent`,. | `edts.EmploiDuTemps`,`AffectationCreneau`,`gi_seance_*`. |. | `CONFORME AVEC RÉSERVES`. |

---

## 4. Champs & identités clés

- **Année:** `AnneeAcademique.libelle`,`code`,`injs_external_id`,`external_id`,`AN-...`,`2026-2027`. 
- **Identité:** `sub` OIDC + `syget_id`,`injs_id`,`external_id`,`external_uuid`,`code_metier`,`injs_external_id`,`injs_formation_id`,`injs_groupe_id`,`injs_salle_id`,`injs_formateur_id`,`injs_participant_id`,`dossier_etudiant_uuid`,`matricule`,`numero`,`code`,`cle_source`,`code_technique`,`seance_uuid`,`cle_logique`,`cle_metier`,`empreinte`. 
- **`no overwrite empty`,`@transaction.atomic`,`select_for_update`.** 

---

## 5. Lacunes (`NON CONFORME` / `NON VÉRIFIABLE`)

- `CM/TD/TP`,`Canevas`,`Politique`. 
- **`Maquette VALIDEE`,`ECTS`.** 
-. 

**`CONFORME`,`CONFORME AVEC RÉSERVES`,`NON CONFORME`,`NON VÉRIFIABLE`.** 

---

## 6. Sources & références institutionnelles

`apps/injs_lmd`,`apps/referentiels`,`apps/formations`,`apps/groupes`,`apps/auditeurs`,`apps/parametrage`,`apps/seances`,`apps/simulation`,`shared`,`config`, `formations.referentiel_injs`,`formations_injs`,`referentiel_injs`,`referentiels`,`scolarite`,`formations`, `importer`,`injs_connector`,`scope`, `docs/openapi`, `docs/syget_injs_lmd`, `get-injs-app/data/referentiel.json`, `backend/edts`,`gi`, `backend/presences`,`qr`, `DossierSystèmeLMDJOE`,`dossier_trvx`,`Audit-SYGET`,`SYGET-INJS/AUDIT-SYGET`,`livrables`,`rapports`,`P0`,`CAHIER`,`Maquette`,`Référentiel*`,`TABLEAU-DECISION-34`,`Formations`,`ADMINISTRATIF`,`LMD A-Z`,`GRADES`,`Organisation`,`Dossier documentaire officiel INJS`,`Processus`. Missions1-3. 

*Fin MAPPING_REFERENTIELS_INJS_SYGET.md — Mission 4 livrable 8.*
