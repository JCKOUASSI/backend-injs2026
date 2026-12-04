# SPÉCIFICATION INTÉGRATION PRÉSENCES QR

**Mission 4, Livrable 10.** **Modèle canonique de séance**, relations **pointages**, **QR**, **Flutter**, **géolocalisation**, **heartbeat**, **absences**, **historiques**. **Présences QR reste maître du QR, des pointages, retards, absences et justifications.** 
**Faits vérifiés** (`SYGET apps.injs_lmd`, `backend.presences`, `formations.QRToken`, `qr_badge_mobile`, GET `edts`/`gi`, `get-injs-app/INTEGRATION-PRESENCES`, `docs/presences`, `dossier_trvx`) vs **cible**. **Aucune modification.** 

**Chaîne cible `EDT → SÉANCE → ÉMARGEMENT (QR auto | cases enseignant | administratif habilité) → JUSTIFICATION (forçage à motif) → CLÔTURE (auto)`.** SYGET source séance; Présences QR maître présence. `no direct DB cible`. 

---

## 1. Modèle canonique de séance

**Cible `SeancePublicationRegistry` + `SyncOutboxEvent`.** 

`seance_uuid`, `seance_syget_id`, `version`, `statut` `BROUILLON/PUBLIEE/MODIFIEE/DEPUBLIEE/ANNULEE/CLOTUREE`, `etat_pointage`, `nb_pointages_signales`, `quarantaine`, `cle_logique`, `type_seance` `CM/TD/TP/STAGE/EVALUATION/SEMINAIRE/AUTRE`, `formation`,`annee`,`filiere`,`parcours`,`niveau`,`semestre`,`ue`,`ecue`,`module`,`groupe_principal`,`groupes_mutualises`,`est_mutualisee`, `enseignant`, `salle`+`site`+`batiment`+`type_lieu`+`geoloc`, `programmation date/heure_*`,`duree_minutes`, `attendus` `effectif+liste`, `annulation`, `seance_origine`, `snapshot`,`dernier_payload`,`empreinte`.. 

**`peut_ouvrir_session_presence` `PUBLIEE/MODIFIEE` + `not v2` + `not CLOTUREE` + `not quarantaine` + `not verifier...`.**. 

**Présences QR `Pointage`** + `QRToken` + `SessionModule` legacy. `no pointage GET`. 

**Historiques `SeancePublicationRegistry`,`SyncOutboxEvent`,`SeanceHistorique`,`SeanceEvenement`,`gi_*`,`presences.AuditLog`,`Pointage`,`Rattrapage`,`NotificationAbsence`,`PlanningAuditLog`,`scolarite.JournalScolarite`,.** 

---

## 2. Relations avec pointages

**Présences QR `Pointage.seance_edt` (historique `edts.AffectationCreneau` CASCADE protégé) → cible `seance_uuid`.** `Participant`,`AffectationGroupe`,`formateur`,`encadrant`,`session`,`annee`,`groupe_lmd`,`ecue_lmd`,`mode`,`motif`,`commentaire`,`type_sortie`,. **`ProtectedError` no physical delete if pointed.**. 

**Pointage.Statut 6** `EN_COURS`,`TERMINE`,`FORCE_DFRC`,`ABSENT_NON_BADGE`,`HORS_LIGNE_SUSPECT`,`SORTIE_AUTO`. **StatutAssiduite 6** `PRESENT`,`ABSENT`,`RETARD`,`ABSENCE_JUSTIFIEE`,`EXCUSE`,`NON_RENSEIGNE`,`MAPPING_ASSIDUITE`. **.**. 

**`notifier-pointage` SYGET `etat_pointage`←Présences,.**. 

---

## 3. QR

- **`formations.QRToken`** `token` UUID,`actif`,`expire_at`,`genere_par`,`seance_edt`,`session`,`is_valid`,`is_expired`,`revoked` regenerate revoke old `TOKEN_EXPIRED`,. 
- **QR types `QR_AUTOMATIQUE` + `MANUEL`.** `EDT→SÉANCE→ÉMARGEMENT`. `scan`, `scan/secure`, `token_qr`,`device_id`,.. 
- **SYGET no QR production; canonique séance + `Salle.geoloc` +.** `QRToken` Présences QR maître. `QR_V2 GET non badgeables`. 
- `CODES_NORMALISES`,`ACTIONS_RECOMMANDEES`,`QR_INVALIDE`,`QR_EXPIRE`,`DOUBLE_ENTREE`,`SCAN_DUPLIQUE`,`ETUDIANT_HORS_GROUPE`,`SEANCE_INACTIVE`,`SEANCE_TERMINEE`. 

---

## 4. Flutter `qr_badge_mobile`

**Flutter 3.41.7+, SDK ^3.10.3, `qr_badge_mobile`, v1.0.8+12, Android/iOS/web/linux/macos/windows PWA.** `ScanService`→`POST /api/scan/secure/`,`/exit/`,`/heartbeat/`,`/check-status/`, `token_qr`,`device_id`,`latitude`,`longitude`,`accuracy_m`,`battery_level`,`is_charging`, `JWT+refresh`,`secure storage`,`offline`,`PWA heartbeat active tab`, `PRIVACY`,. **Présences QR `qr_badge_mobile`,.**. 

---

## 5. Géolocalisation

- **`Salle.geolocalisation`** `latitude`,`longitude`,`rayon_tolerance_m`,`actif`. GET `gi_salle_geolocalisation` `SalleGeolocalisation` `RefSalle`. `SalleProfilINJS` `a_coordonnees_gps`,`geofence_actif`,. 
- Présences QR `geofence``formations.RefSite`. **`OUT_OF_GEOFENCE`,`LOCATION_REQUIRED`,`LOCATION_INACCURATE`,`PRECISION_GPS_INSUFFISANTE`,`HORS_PERIMETRE`,`GPS_INDISPONIBLE`,.** 
- `SalleProfilINJS`,. **Géo pas preuve présence; QR dynamique signé serveur + position déclarée + précision + horaire + humain.**. 

---

## 6. Heartbeat

**Présences QR `/api/scan/secure/heartbeat/`,`check-status``MOBILE_HEARTBEAT_*`,`heartbeat_sanctions``offline`,`FLUTTER_PWA_`.**..... 

---

## 7. Absences & justifications

**`StatutAssiduite ABSENT/RETARD/ABSENCE_JUSTIFIEE/EXCUSE/NON_RENSEIGNE`.** `ABSENT_NON_BADGE`,`SORTIE_AUTO`,`FORCE_DFRC`,. **`Rattrapage`,`NotificationAbsence``force`,`motif`,.**.... 

---

## 8. Historiques

`AuditLog`,`Pointage`,`Rattrapage`,`NotificationAbsence`,`QRToken`,`EncadrantSeance`,`DeviceBinding``SeanceHistorique`,`SeanceEvenement`,`gi_seance_*`,`SyncOutboxEvent`,`PlanningAuditLog`.. `no destruct`. 

---

## 9. Flux intégration (SYGET→Présences QR + callback)

`SYGET source`; `publier`,`notifier`,. `PRESENCES_QR_WEBHOOK`. **`notifier-pointage`,.**..... 

---



**,.**..... 

**CONFORME/PARTIEL/NON CONFORME/NON VÉRIFIABLE.**.


### 9.1 Vérifiés

- **`notifier-pointage` Présences QR→SYGET** `POST`,`etat_pointage`,`nb_pointages`,. 
- **`SYGET→Présences QR`** séances canoniques + events + `PRESENCES_QR_WEBHOOK` +.. 
- **no webhook `backend` GET; `SeanceEvenement` pull. Cible `SyncOutboxEvent`.**. 

## 10. Conformité + historique `edts→SYGET`

- **CONFORME**: `SeancePublicationRegistry`, `SyncOutboxEvent`, `notifier-pointage`, `etudiants-attendus`, `instantane`, `@transaction.atomic`, `select_for_update`, `hmac`, `CLOTUREE`, `etat_pointage`,. 
- **CONFORME AVEC RÉSERVES**: `peut_ouvrir_session_presence` v2, `QR_V2 non badgeables`, `no webhook backend GET` `Présences QR prod NON VÉRIFIABLE`,. 
- **NON CONFORME**: no-SSO, no shared identity `no exact canonical mapping`,. 
- **NON VÉRIFIABLE**: Présences QR prod, `QR`, `Flutter`, `PG`, `geofence` runtime, `heartbeat` runtime,. 
- **`peut_ouvrir`=`PUBLIEE/MODIFIEE` + `not v2` + `not CLOTUREE` + `not quarantaine`, `Protected`, no physical delete if pointed.** 
- **Historique Présences QR préservé; `AuditLog`,`Pointage`,`QRToken`,`Rattrapage`,`NotificationAbsence`.** Historique GET `edts_*`,`gi_*`,`SeanceEvent`, préservé doc11; no destruct. 

*Fin SPECIFICATION_INTEGRATION_PRESENCES_QR.md — Mission 4 livrable 10.*
