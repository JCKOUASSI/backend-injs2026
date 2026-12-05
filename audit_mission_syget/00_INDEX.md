# 00 — INDEX DES LIVRABLES (Mission : remplacement GET INJS APP par SYGET)

**Dossier :** `/Users/jckouassi/injslmd-112026/audit_mission_syget/`. **Date :** 2026-12-03. **Mode :** audit/conception documentaire, **lecture seule, aucune modification applicative, aucune migration/base, aucun déploiement, aucune suppression, aucun commit poussé**.
**Dépôt principal :** `JCKOUASSI/backend-injs2026` (`/Users/jckouassi/injslmd-112026`, **non Git racine**). **SYGET :** `SYGET-INJS` (Django 5.2.20+Unfold, Git `epdtinjs-abj`, HEAD `6e650876`, branche `arena/e42869d7-epdtinjs-abj`). **INJS LMD :** `backend`+`frontend` (Django 5.1.4+DRF, React). **GET INJS APP :** `backend/edts`+`/edt`+`/api/edts`. **Présences QR :** `backend/presences`+`qr_badge_mobile`.

**Organisation six missions.** Mission 1 = docs 1-2 ; 2 = 3-4 ; 3 = 5-7 ; 4 = 8-10 ; 5 = 11 ; 6 = 12 + revue cohérence. **`00_INDEX.md`.**

---

## 1. Douze documents obligatoires + index

| # | Livrable | Mission | Statut | Fichier |
|---|---|---|---|---|
| **0** | Index | — | **Produit (final, Mission 6)** | `00_INDEX.md` |
| **1** | `AUDIT_COMPLET_SYGET.md` | **Mission 1** | **Produit** | `audit_mission_syget/AUDIT_COMPLET_SYGET.md` |
| **2** | `AUDIT_GET_INJS_APP.md` | **Mission 1** | **Produit** | `audit_mission_syget/AUDIT_GET_INJS_APP.md` |
| **3** | `INVENTAIRE_EXHAUSTIF_MENUS_SYGET.md` | **Mission 2** | **Produit** | `audit_mission_syget/INVENTAIRE_EXHAUSTIF_MENUS_SYGET.md` |
| **4** | `MATRICE_REMPLACEMENT_GETINJS_PAR_SYGET.md` | **Mission 2** | **Produit** | `audit_mission_syget/MATRICE_REMPLACEMENT_GETINJS_PAR_SYGET.md` |
| **5** | `ARCHITECTURE_INTEGRATION_SYGET_INJS_LMD.md` | **Mission 3** | **Produit** | `audit_mission_syget/ARCHITECTURE_INTEGRATION_SYGET_INJS_LMD.md` |
| **6** | `CONTRAT_API_SYGET_INJS_LMD.md` | **Mission 3** | **Produit** + `CONTRAT_API_SYGET_INJS_LMD.openapi.yaml` | `audit_mission_syget/CONTRAT_API_SYGET_INJS_LMD.md` |
| **7** | `SPECIFICATION_SSO_SYGET_INJS.md` | **Mission 3** | **Produit** | `audit_mission_syget/SPECIFICATION_SSO_SYGET_INJS.md` |
| **8** | `MAPPING_REFERENTIELS_INJS_SYGET.md` | **Mission 4** | **Produit** | `audit_mission_syget/MAPPING_REFERENTIELS_INJS_SYGET.md` |
| **9** | `SPECIFICATION_SYNCHRONISATION_SEANCES.md` | **Mission 4** | **Produit** | `audit_mission_syget/SPECIFICATION_SYNCHRONISATION_SEANCES.md` |
| **10** | `SPECIFICATION_INTEGRATION_PRESENCES_QR.md` | **Mission 4** | **Produit** | `audit_mission_syget/SPECIFICATION_INTEGRATION_PRESENCES_QR.md` |
| **11** | `PLAN_MIGRATION_ET_BASCULE.md` | **Mission 5** | **Produit** | `audit_mission_syget/PLAN_MIGRATION_ET_BASCULE.md` |
| **12** | `PLAN_TESTS_E2E.md` | **Mission 6** | **Produit** | `audit_mission_syget/PLAN_TESTS_E2E.md` |

**Rapports de mission :** `RAPPORT_MISSION_1.md` … `RAPPORT_MISSION_6.md`. 

---

## 2. Faits vs hypothèses vs recommandations + statuts

**Statuts** `CONFORME / CONFORME AVEC RÉSERVES / NON CONFORME / NON VÉRIFIABLE`. **Fait vérifié** (source/`manage.py check`/`git`/`curl`/`apps.get_models`) ≠ **hypothèse** ≠ **recommandation**. **Preuve** `chemin:ligne`,classe,fonction,modèle,route,contrainte,test,commande. **Rien inventé.** 

**Objectif :** SYGET unique EDT, **menus/fonctionnalités/règles/algorithmes/workflows préservés**, **GET INJS remplacé pas 2e système**, **historique GET INJS préservé**, **communication bidirectionnelle + séances publiées→Présences QR**, **API sécurisées synchrone+outbox**, **INJS LMD maître identités**, **SYGET maître EDT**, **Présences QR maître présence**, **SSO** (Mission 3), **migration additive non destructive** (Mission 5), **non reconstruction SYGET**, **non simplification**. 

**Interdictions respectées.** 

*Index final — Mission 6. 12/12 livrables. Revue cohérence globale : `RAPPORT_MISSION_6.md`.*
