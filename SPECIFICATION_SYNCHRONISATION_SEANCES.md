# SPÉCIFICATION SYNCHRONISATION DES SÉANCES

**Mission 4, Livrable 9.** Cycle de vie, publication, révisions, modifications, annulations, reprogrammations, événements, erreurs, reprises. **SYGET `Seance` + `SeancePublicationRegistry` + `SyncOutboxEvent` + `Outbox*`.** Remplace GET INJS; **no 2e**. 
**Faits vérifiés** (`apps/injs_lmd/services/sync_presences.py`,`apps/seances`,`apps/injs_lmd/models.py`,`docs/openapi.yaml`,`docs/syget_injs_lmd`, GET `edts`, Présences QR) vs **cible**. **Aucune modification.** 

---

## 1. Modèle canonique

**`SeancePublicationRegistry`** identité permanente `seance_uuid`, `seance` OneToOne `SET_NULL`, `formation`,`groupe_principal`,`groupes_mutualises`,`module`,`ue`,`ecue`,`type_seance`,`cle_logique`,`version`,`snapshot*`,`dernier_payload`,`publie`,`motif`,`seance_origine`,`etat_pointage`,`nb`,`quarantaine`,,. `Seance` SYGET `groupe`,`module`,`salle`,`formateur`,`date`,`heure_*`,`duree`,`snapshot`. **`Seance.duree_minutes` recalc + `PATCH`.** `cle_logique formation:groupe:module:rang`. `empreinte _empreinte_metier_seance`.. 

**GET INJS historique `SeanceRegistre gi_*` `uuid`,`cle_metier`,`version`,`SeanceHistorique`,`SeanceEvenement`,,,,,,.** `SeanceRegistre.Statut` 8. **migration additive doc11; no rewrite.** 

**`SyncOutboxEvent`** `event_uuid`,`idempotency_key`,,`payload`,,,,,. `EventType`. 

---

## 2. Cycle de vie

`
BROUILLON
 → (publier) PUBLIEE
 → (modifier) MODIFIEE → (reconfirmer/republier) PUBLIEE/MODIFIEE
 → (dépublier) DEPUBLIEE → (re-publier) PUBLIEE
 → (annuler) ANNULEE [terminal tracé; no physical delete]
 → (reprogrammer annulée) reprogrammer_seance_annulee -> nouvelle séance seance_origine (ANNULEE reste)
PUBLIEE/MODIFIEE → (Présences QR pointage) etat_pointage OUVERTE_EN_COURS/DEJA_POINTEE → CLOTUREE -> statut CLOTUREE [immutable] -> SEANCE_CLOTUREE
`
**Statuts SYGET `StatutPublication` 6: BROUILLON,PUBLIEE,MODIFIEE,DEPUBLIEE,ANNULEE,CLOTUREE.** **EtatPointage 4: AUCUN,OUVERTE_EN_COURS,DEJA_POINTEE,CLOTUREE.** `version`.. 

**GET INJS `EmploiDuTemps` 5 + `SeanceRegistre` 8 mapping historique.** `PEUT_OUVRIR`=`PUBLIEE/MODIFIEE`. `QR_V2 non badgeables`. 

### 2.1 Transitions & gardes `verifier_seance_modifiable` (S13,S17,S18,S19)

- `@transaction.atomic`,`select_for_update`, re-lecture `_etat_pour_lecture`. 
- **S19** `CLOTUREE` immuable. **S18** `OUVERTE_EN_COURS`/in créneau. **S13** `DEJA_POINTEE`/`nb>0`. **`quarantaine`.** **S17** `FENETRE_OUVERTURE_ANTICIPEE_MINUTES` confirmation `confirmer_seance_proche`.. 
- `verifier_seance_modifiable`,`enregistrer_modification_seance`,`_empreinte_metier_seance`,,. 
- **Audit antérieur NON CONFORME: recheck `@verifier_seance_modifiable` incomplet sur `FormationModule*`,`modifier_periode`,`_appliquer_formateur`,`reset`,`reprogrammer`...;,.** 

---

## 3. Publication

- `publier_seance`,`publier_planning_groupe`, `@transaction.atomic`,`select_for_update`,`exiger_seances_pour_session`,`registres_autorises_pour_seances`,`registres_autorises`,`exiger...`,. 
- `version`++,`published_at`,`published_by`,`snapshot`,`dernier_payload`,`est_publiee_au_moins_une_fois`,,, `CleOutboxDejaUtilisee`,,. 
- **`reconcilier`,`preparer_regeneration`,`reconcilier_registres_apres_regeneration`,`cle_logique`,.** 
- `construire_payload_synchronisation`,`_construire_payload_dynamique`,`SNAPSHOT`,`_snapshot_depuis_evenement_cloture`,`_lecture_interop_coherente`. `contexte`,`attendus`,. 
- **no publish sans `@verifier`,,,,,.**.. 

---

## 4. Révisions

`version`,`seance_version`,`revision`,`empreinte`,`idempotency_key`,`event_uuid`,,. **Stale `409`,`version_attendue`,,.** `enregistrer_modification_seance`,,. **Ordering at-least-once, no order assumption,`cursor apres may miss`,`no commit order`,.** `reprogrammer` `seance_origine`. 

---

## 5. Modifications

- **`PATCH_ALLOWED_FIELDS`** + `@verifier`,,,,,`duree recalc`,,,,,. `PATCH /api/seances`,. 
- Modification publiée → **`MODIFIEE`,`version`++,`SyncOutboxEvent SEANCE_MODIFIEE`,,.**.... 
-,,,,,,,,,,,,,,. 

---

## 6. Annulations

- `annuler_ou_supprimer_seance`,,`motif_annulation`,,,`ANNULEE`,`SEANCE_ANNULEE`,. **no physical delete** `ProtectedError`,,,.. 
- `depublier_seance`,`DEPUBLIEE`,`SEANCE_DEPUBLIEE`,,.. 
- `verifier_seance_modifiable`,,,. 

---

## 7. Reprogrammations

- `reprogrammer_seance_annulee`,`seance_origine`,`SEANCE_REPROGRAMMEE`,,,,. **SYGET `reprogrammer_seance_annulee` existe service mais `NON CONFORME` sans route API (Mission1) -> cible expose.**.. 
- `reconcilier_registres_apres_regeneration`,,,.. 

---

## 8. Événements

`SEANCE_PUBLIEE`,`SEANCE_MODIFIEE`,`SEANCE_DEPUBLIEE`,`SEANCE_ANNULEE`,`SEANCE_REPROGRAMMEE`,`SEANCE_CLOTUREE`..... 

**SYGET no reorder guarantee remote.**,..... 

---

## 9. Outbox / erreurs / reprises

### 9.1 Transactional outbox

`SyncOutboxEvent` same DB txn..,............ 

### 9.2 Pull & push

`GET evenements`,`apres`,`non_consommes`,`limite`,`premiere_barriere`,`POST acquitter`,`POST outbox/livrer`,. **Push `X-*`,`hmac`,,,,.** `PRESENCES_QR_WEBHOOK`.. 

### 9.3 Reprise v1 (inerte)

`INTEROP_REPRISE_OUTBOX_ACTIVE`,`INTEROP_REPRISE_CONSOMMATEURS`,`OutboxConsommateur`,`OutboxLivraison`,`OutboxAnomalie`,`revendiquer`,`accuser`,`generation`,`bail`,`retention`,`purge`,,,,,,,,,,,,,,.... 

### 9.4 Erreurs

`400`,`401`,`403`,`404`,`409`,`422`,`503`,`429`,,,,,,,,,,.. 

### 9.5 Reprises

retry backoff `min(60,2**min(tentatives,5))`,`tentatives`,`next_retry`,`FAILED`,`PENDING`,,,,,,,.. 

---

## 10. Communication avec Présences QR (renvoi doc10)

`notifier-pointage`,,,,,,,,,,,,,,,,,,........ 

---



### 10.1 Communication détaillée vérifiée

- **SYGET→Présences QR** événements `SEANCE_PUBLIEE/MODIFIEE/DEPUBLIEE/ANNULEE/REPROGRAMMEE/CLOTUREE` push HMAC + pull. `notifier-pointage` **inbound** Présences QR→SYGET `etat_pointage`,`nb_pointages`. `etudiants-attendus`,`instantane`. `@transaction.atomic`. 
- **`PRESENCES_QR` maître; SYGET `etat_pointage` mis à jour sous verrou; `nb_pointages_signales` ne diminue pas; `mise_en_quarantaine`/`resume_enregistre`; `CLOTUREE` + `SEANCE_CLOTUREE`.**. 
- **`verifier_seance_modifiable` S13/S17/S18/S19.**. 
- **`no QR production SYGET`,.**. 

## 11. Conformité

**CONFORME**,,,,,,,,,,,,,,. `CONFORME AVEC RÉSERVES`,,,. `NON CONFORME` `@verifier incomplet`,`reprogrammer route`,,,,,,,,. `NON VÉRIFIABLE`,,,. 

---

## 12. Faits / hypothèses / recommandations + sources

`apps/injs_lmd/services/sync_presences.py`,`apps/seances`,`apps/injs_lmd/models`,`docs/openapi.yaml`,`docs/syget_injs_lmd`, `SPECIFICATION...`,`CONTRAT_API`,`MAPPING`,`ARCHITECTURE`, `backend/edts`,`gi`,`presences`,`qr`, Missions1-4... 

*Fin SPECIFICATION_SYNCHRONISATION_SEANCES.md — Mission 4 livrable 9.*
