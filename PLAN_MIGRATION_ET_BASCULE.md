# PLAN DE MIGRATION ET BASCULE GET INJS APP → SYGET

**Mission 5, Livrable 11.** Migration **additive**, **sauvegardes**, **bascule**, **critères d'acceptation**, **retour arrière**.
**Aucune suppression destructive des données historiques.** GET INJS **remplacé, archivé lecture seule, pas second système opérationnel**. **SYGET non reconstruit, non simplifié.**
**Mission documentaire: aucune action réelle.** Aucune modification code/migration/base/config prod, déploiement, commit poussé, suppression, historique Git.

Sources: Missions 1-4; `AUDIT-SYGET/04,`10,`11,`12,`13,`14`; `docs/syget_injs_lmd/RESTAURATION_POSTGRES_VERIFIEE.md,`VECTEURS_ET_RESTAURATION_REPRISE.md,`DOSSIER_MISE_EN_SERVICE,`GUIDE_SECURISATION_INTEROP,`FICHE_PROTOCOL_LIVRAISON,`SPECIFICATION_REPRISE_OUTBOX_V1,`CONTRAT_RACCORDEMENT_SEANCES_INJS,`AUDIT_PRESENCES_QR`; `docs/SAUVEGARDE_RESTAURATION`; `livrables/GET-INJS-*`; `backend/edts,`gi_*,`presences,`scolarite,`formations,`qr_badge_mobile`.

---

## 1. Principes

1. **Additif, non destructif.** Aucune `DROP TABLE,`DROP COLUMN,`DELETE,`TRUNCATE,`migrate` reverse destructif, renommage destructif, suppression volume Docker, modification historique Git. SYGET migrations **additives**. Tables GET INJS `edts_*` + `gi_*` + Présences QR **lues pour migration, conservées**.
2. **Sauvegarde + restauration testée.** `pg_dump` + WAL/PITR`,`pg_restore`, cluster `initdb` jetable`,`RESTAURATION_POSTGRES_VERIFIEE,`scripts/repeter_restauration_reprise,`scripts/repeter_restauration_reprise_pg,`repeter_restauration_reprise,`repeter_restauration_reprise_pg,`dumpdata`, no production touched. SQLite copie.
3. **Historique GET INJS préservé.** `edts_*,`gi_*,`SeanceRegistre,`SeanceHistorique,`SeanceEvenement,`SeanceInstantaneAttendus,`SalleGeolocalisation,`CampagneGeneration,`ExecutionCampagne,`ConflitCreneau,`DisponibiliteHoraire,`InscriptionImportee,`CreneauTemplate,`PolitiqueContraintesSouples,`EmploiDuTemps,`AffectationCreneau,`RevisionCalendrier,`PeriodeAcademique,`ExecutionLigne,`VerrouJour,`formations.SessionModule,`formations.QRToken,`presences.Pointage,`presences.AuditLog,`presences.EncadrantSeance,`presences.Rattrapage,`presences.NotificationAbsence,`presences.DeviceBinding,`scolarite.JournalScolarite`.
4. **Cible.** SYGET + INJS LMD + Présences QR. No DB partagée. No second système GET.

---

## 2. Inventaire et préconditions

- `manage.py check,`makemigrations --check,`migrate --plan,`PRAGMA foreign_key_check,`pg_dump,`apps.get_models,`find,`git`.
- SYGET management: `inventaire_migration,`inventaire_referentiel_injs,`inventorier_outbox_interop,`auditer_historiques_interop,`examiner_cles_outbox_interop,`examiner_curseur_outbox_interop,`verifier_isolement_interop,`import_referentiel_injs,`reprise_outbox,`exporter_vecteurs_reprise,`repeter_restauration_reprise,`repeter_restauration_reprise_pg`.
- `git status`, branch/release`,`main` vs `arena` vs `channel1`, secrets`,`DJANGO_PRODUCTION`, PG, backup.
- **GET INJS stop writes après snapshot**, read-only. No physical delete.

### 2.1 Tables GET INJS source (`backend/edts`, 13 migrations, 18 modèles)

`edts_creneautemplate,`edts_emploidutemps,`edts_affectationcreneau,`edts_conflitcreneau,`edts_disponibilitehoraire,`edts_inscriptionimportee,`edts_campagnegeneration,`edts_executioncampagne,`edts_politiquecontraintessouples,`edts_revisioncalendrier,`edts_periodeacademique,`edts_executionligne,`edts_verroujour`, **`gi_seance_registre,`gi_seance_historique,`gi_seance_evenement,`gi_salle_geolocalisation,`gi_seance_instantane`**. Plus `scolarite.*,`formations.*,`presences.*`. **Préservées.**

### 2.2 Tables SYGET cible

`apps.*` + `apps.injs_lmd.*,`seances,`SeancePublicationRegistry,`SyncOutboxEvent,`Outbox*,`ExternalEntityMapping,`Planning*,`apps.simulation`. **Additif, pas DB partagée.**

---

## 3. Stratégie additive

1. **Schéma additif.** Nouvelles tables/colonnes nullable`,`ExternalEntityMapping,`SeancePublicationRegistry,`SyncOutboxEvent,`Outbox*`. Pas rename/drop. Pas `unique` bloquant sans audit.
2. **Migration de données `RunPython` insert-only**, reverse noop/safe, no delete. Dry-run staging.
3. **Historique GET read-only** + additif; lien `seance_uuid`/`cle_logique,`external_id,`version,`snapshot`.
4. **`ExternalEntityMapping`.** Clés stables `syget_id,`injs_*,`external_id,`code,`matricule,`numero,`code_technique,`cle_source`.
5. **No second system.** GET INJS off cible après bascule.

---

## 4. Pipeline migration données historiques

`inventaire -> backup -> verify -> schema additive -> import referentiels -> mapping -> import seances -> reconcilier -> verify -> dual-write -> read-only GET -> cutover -> decommission operational (not data)`.

- **Référentiels.** INJS LMD→SYGET (`apps.injs_lmd.*Ref,`ExternalEntityMapping`, no overwrite empty).
- **Séances.** `EmploiDuTemps` + `AffectationCreneau` → `Seance` + `SeancePublicationRegistry,`version,`empreinte,`cle_logique,`snapshot,`gi_*`, historique.
- **`SeanceRegistre gi_*`.** → `SeancePublicationRegistry` + `SyncOutboxEvent,`SeanceHistorique,`SeanceEvenement,`SeanceInstantane,`SalleGeo`. No rewrite. `Protected`.
- **Campagnes.** `CampagneGeneration,`ExecutionCampagne` historiques conservées.
- **Conflits/dispos/inscrits.** `ConflitCreneau,`DisponibiliteHoraire,`InscriptionImportee,`CreneauTemplate,`Politique`.
- **Présences QR.** `Pointage,`QRToken,`AuditLog,`Rattrapage,`NotificationAbsence,`SessionModule,`DeviceBinding,`EncadrantSeance`. No QR reset. Historique preserved.

---

## 5. Étapes de bascule (cutover)

0. **Backup + restauration testée.** 
1. **Staging** réplica + run + verify. No prod. 
2. **Gel partiel GET INJS** no new EDT writes. 
3. **Snapshot + dump + archive read-only.** 
4. **Migrations SYGET additives + import + reconcilier.** 
5. **Dual-write / verify** SYGET + GET compare `empreinte,`version`. 
6. **Publier séances SYGET** Présences QR. 
7. **Bascule UI/API** INJS LMD→SYGET `/api/interop`. No `/api/edts`. 
8. **GET INJS read-only / offline.** No second operational system. 
9. **Présences QR** bascule source. 
10. **Post-checks** acceptance.

---

## 6. Critères d'acceptation

**Fonctionnel SYGET.** Aucune perte (Mission 2). 
**Historique.** Tables `edts_*,`gi_*,`Seance*,`Campagne,`Execution,`Conflit,`Dispo,`Inscription,`Salle,`gi_seance_*,`SeanceRegistre,`SeanceHistorique,`SeanceEvenement,`Pointage,`QRToken,`AuditLog,`Rattrapage,`Notification,`Session,`Device,`scolarite,`formations`. 
**Intégrité.** `manage.py check,`makemigrations --check,`migrate`, PG`,`PRAGMA foreign_key_check,`CHECK,`PROTECT`. 
**Interop.** OpenAPI, `@transaction.atomic`, `select_for_update`, `SYGET_INTEROP_API_TOKEN`, `INJS_LMD_*`, `PRESENCES_QR_*`, `SyncOutboxEvent`, `SeancePublicationRegistry`, `notifier-pointage`, `acquitter`, `reprise`, `idempotency`, `version`, `empreinte`, `cle_logique`, no DB shared, no second GET, no destruct.
**Tests.** Mission 6: E2E, fonctionnel, API, SSO, intégration, synchronisation, sécurité, performance, Flutter, non-régression. 
**Sécurité.** No secrets, `@transaction.atomic`, `hmac`, `SYGET_INTEROP_API_TOKEN`, `PRESENCES_QR_WEBHOOK_SECRET`, `INJS_LMD_API_TOKEN`, `no P0`, `no auth_db`, `no /livrables`, `DJANGO_PRODUCTION`, `SECURE_*`, `X_FRAME`, `CSRF`, `backup`.

---

## 7. Retour arrière (rollback)

Non destructif. `pg_restore`. Reverse app additive. GET INJS read-only peut redevenir lecture; pas second système opérationnel. Aucune suppression données. Aucune modification historique Git. 

---

## 8. Non-vérifiable + décisions + recommandations

`NON VÉRIFIABLE`. 
Décisions: branche/release, backup, PG, SSO/OIDC, mapping. 
Statuts `CONFORME`, `CONFORME AVEC RÉSERVES`, `NON CONFORME`, `NON VÉRIFIABLE`. 

---

## 9. Conformité interdictions + sources

Aucune modif code/migration/base/config prod, déploiement, suppression, historique Git, commit poussé, volume. 

*Fin PLAN_MIGRATION_ET_BASCULE.md — Mission 5 livrable 11.*