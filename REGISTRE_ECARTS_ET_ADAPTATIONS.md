# REGISTRE DES ECARTS ET ADAPTATIONS

**Mission 2, Livrable 4.** Registre des écarts identifiés entre GET INJS APP et SYGET, avec adaptations nécessaires.

**État :** Produit sur base analyse code source lecture seule. Aucun code/migration/base/config modifié.

---
## 1. Écarts Critiques (NON CONFORME)

| # | Fonctionnalité GET INJS APP | Écart SYGET | Adaptation nécessaire | Dépendance INJS-LMD |
|---|---|---|---|---|
| 1 | Tableau de bord `/edt` (React) | **Absent** pas de frontend Recréer tableau de bord dans nouveau frontend Django par défaut | INJS-LMD racine (étudiants, groupes, formations) |
| 2 | Menu Campagnes génération | **Absent** dans SYGET | Créer menu campagne nouvelle navigation | Menu auditeurs/groupes/formations |
| 3 | Menu Audit données | **Absent** interface d'audit | Adapter commandes `verifier_canevas`, `benchmark_getinjs` | Validations constraints TOUJOURS présentes |

---
## 2. Écarts CONFORME AVEC RÉSERVES

| # | Fonctionnalité GET INJS APP | Écart SYGET | Adaptation nécessaire | Dépendance INJS-LMD |
|---|---|---|---|---|
| 8 | Menu Referentiels | **Partiel** SYGET a apps `referentiels`, `groupes`, `formations` | Vérifier recouvrement données référentielles | `referentiels`, `groupes`, `formations` |
| 9 | Document Conception | **Partiel** document conservé comme référence | Rendre document accessible via SYGET ou conservé séparément | Existe GET INJS App en tant que fichier docs |
| 10 | Menu Simulation | **Partiel** Vérifier capacités SYGET | Vérifier les features app `simulation` | Moteur simulation feature clé |

---
## 3. Écarts CONFORME (fonctionnalités préservées)

| # | Fonctionnalité GET INJS APP | Statut SYGET | Adaptation nécessaire | Dépendance INJS-LMD |
|---|---|---|---|---|
| 14 | Canevas horaire | **CONFORME** conservé | Aucun | Non applicable |
| 15 | Contraintes C1-C9 | **CONFORME** conservées | Aucun | Non applicable |
| 16 | Structure formations/UE/ECUE | **CONFORME** conservée | Aucun | Non applicable |

---
## 4. Fonctionnalités SYGET À PRESERVER (non remplacées)

**Ces fonctionnalités SYGET doivent absolument être conservées et ne figurent pas dans le remplacement GET INJS APP → SYGET :**

- **Canevas horaire** (6 journées × 4 plages = 24 créneaux) —CONFORME
- **Contraintes C1-C9** —CONFORME
- **Structure formations/UE/ECUE** —CONFORME
- **Moteur simulation** EXISTS (non simplifié) —CONFORME AVEC RÉSERVES
- **RBAC 4 rôles + scope** —CONFORME AVEC RÉSERVES
- **API OpenAPI 3.0.3** —CONFORME
- **124 tests PG** —CONFORME
- **`manage.py check` → 0 issue** —CONFORME
- **Socle Django 5.2.20 + Unfold** —CONFORME
- **8 apps + shared** —CONFORME

**Aucun deuxième moteur de gestion des emplois du temps ne doit subsister comme système opérationnel concurrent.**

---
## 5. Adaptations INJS-LMD Spécifiques

| # | Adaptation | Description | Impact |
|---|---|---|---|
| 1 | Interface utilisateur | Django templates vs React GET INJS | Remplacer composants React par templates Django |
| 2 | Algorithme génération | Adapter pondere contraints officielles | Intégrer pondérations constraints C1-C10 |
| 3 | Contraintes souples `PolitiqueContraintesSouples.actives` | `False` par défaut (non `True`) | Décision §5 non encore officialisée |
| 4 | Intégration Présences QR | Interop `/injs-lmd/synchronisation`, `/api/interop/` | Chaîne présences QR maître présence |
| 5 | Modèle canonique séance | Arbitrer `AffectationCreneau` vs `gi_*` vs `SeancePublicationRegistry` | Mission 4 doc 10 non effectuée |
| 6 | Fuseau horaire | `Europe/Paris` vs `Africa/Abidjan` | Décision infrastructure non effectuée |
| 7 | Décisions §5 à officialiser | 10 points par responsables INJS | Non techniquement implémentés mais autorisés |

---
## 6. Consignes de non-modification

**Durant cette mission :**
- ✅ Lecture et analyse du code uniquement
- ✅ Corrections documentaires autorisées
- ❌ Aucune modification du code applicatif
- ❌ Aucune migration
- ❌ Aucune modification de base de données
- ❌ Aucune modification de configuration
- ❌ Aucun déploiement
- ❌ Aucun commit ni push

**Statut :** Toutes les observations ci-dessus respectent ces contraintes.
**Mission 2 non destructive validée.**