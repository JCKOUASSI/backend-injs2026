# RAPPORT DE MISSION 4

**Mission 4 :** Documents **8, 9, 10** (`MAPPING_REFERENTIELS_INJS_SYGET.md`, `SPECIFICATION_SYNCHRONISATION_SEANCES.md`, `SPECIFICATION_INTEGRATION_PRESENCES_QR.md`).
**Date :** 2026-12-03. **Mode :** conception documentaire, aucune modification.

## 1. Résultats précédents examinés
Missions 1-3 revues. 

## 2. Vérification sources
INJS LMD `scolarite.*`, `formations.*`, `referentiels`, `referentiel_injs`. SYGET `apps.injs_lmd`, `apps.referentiels`, `apps.formations`, `apps.groupes`, `apps.auditeurs`, `apps.parametrage`, `apps.seances`. Sync `sync_presences.py`. Présences QR `backend.presences`, `formations`, `scolarite`, `qr_badge_mobile`. GET `backend/edts`,`gi_*`. 

## 3. Production
Dossier `audit_mission_syget/` :

- **8 `MAPPING_REFERENTIELS_INJS_SYGET.md`** : `ExternalEntityMapping` 20 + `SourceSystem` 3 ; tables INJS↔SYGET↔GET↔QR ; années académiques, formations, parcours, niveaux, semestres, groupes, étudiants, enseignants, salles, UE, ECUE + filière/ecole/mention/maquette/famille/période/séance/site/bâtiment/type/vague/grade/inscription/affectation/indisponibilité ; clés ; `no overwrite empty`. 
- **9 `SPECIFICATION_SYNCHRONISATION_SEANCES.md`** : modèle canonique, cycle de vie, publication, révisions `version/empreinte/idempotency`, modifications, annulations, reprogrammations `seance_origine`, événements 6, erreurs, reprises, outbox pull/push/ack/rejeu/inerte, S13/S17/S18/S19. 
- **10 `SPECIFICATION_INTEGRATION_PRESENCES_QR.md`** : modèle canonique, pointages, QR `QRToken`, Flutter, géolocalisation, heartbeat, absences/justifications, historiques, flux, Présences QR maître. 
- **`RAPPORT_MISSION_4.md`.** 

## 4. Cohérence
doc8↔9↔10↔M3↔M2↔M1. INJS LMD maître, SYGET maître EDT, Présences QR maître, no DB shared, `@transaction.atomic`, `SyncOutboxEvent`, `SeancePublicationRegistry`. 

## 5. Anomalies
Statuts `CONFORME`, `CONFORME AVEC RÉSERVES`, `NON CONFORME`, `NON VÉRIFIABLE`. Non masqué. Exemples : `@verifier_seance_modifiable` recheck incomplet ; `reprogrammer_seance_annulee` route SYGET absente ; no-SSO ; no distributed txn ; no ordering ; reprise inerte ; `QR_V2` non badgeables ; no webhook backend GET ; `AffectationCreneau` vs `gi_*` vs `SeancePublicationRegistry` ; Présences QR prod non vérifiable ; no exact mapping. 

## 6. Décisions en attente
Mapping exact ; `Maquette` ; `CM/TD/TP` ; `QR_V2` ; Présences QR canonique ; `SyncOutboxEvent` vs `SeanceEvenement` ; historiques Mission 5. 

## 7. Conformité
Mission §9 étapes 1-8. 

*Fin RAPPORT_MISSION_4.md.*
