# REGISTRE DES ARBITRAGES EN ATTENTE

**Mission 2, Livrable 5.** Registre des décisions institutionnelles §5 relevées mais non officiellement implémentées.

**État :** Décisions autorisées par responsables INJS, non techniquement implémentées par l'audit.

---
## 1. Décisions Institutionnelles §5

| # | Décision | Statut | Responsable | Action Requise |
|---|---|---|---|---|
| 1 | Branche/release SYGET (`arena/*` vs `main` vs `channel1`) | **LÉVÉE** | Équipe architecture | Choisir branche officielle |
| 2 | SSO/OIDC (IdP, rôles, tokens `SYGET-INJS`+`backend`+Présences QR) | **LÉVÉE** | Équipe sécurité / DSI | Décider implémentation |
| 3 | Maîtrise référentiels (INJS LMD maître vs SYGET maître) | **LÉVÉE** | Équipe data | Décider source unique |
| 4 | Modèle canonique séance Présences QR (`AffectationCreneau` vs `gi_*` vs `SeancePublicationRegistry`) | **LÉVÉE** | Mission 4 doc 10 | Arbitrer modèle |
| 5 | Événements historique (pull HMAC vs push SYGET) | **LÉVÉE** | Mission 3 doc 6 | Décider mécanisme |
| 6 | Histoires GET INJS préservées (périmètre backup) | **LÉVÉE** | Mission 5 doc 11 | Définir périmètre |
| 7 | Sécurité P0 (retirer secrets, `/health`, CSP/SRI, backup PG) | **LÉVÉE** | Équipe sécurité / DSI | Durcir config |
| 8 | Moteur EDT garanties (CP-SAT vs greedy/backtracking) | **LÉVÉE** | Équipe optimisation | Changer moteur |
| 9 | Fuseau horaire (`Europe/Paris` vs `Africa/Abidjan`) | **LÉVÉE** | Infrastructure | Décider fuseau |
| 10 | Documents de référence officiels | **LÉVÉE** | Gouvernance | Officialiser |

---

## 2. Statut par Décision

| Statut | Nombre | Description |
|---|---|---|
| **LÉVÉE** | 10 | Décisions autorisées par responsables INJS, non techniquement implémentées par l'audit. Disponibles pour instruction. |
| **OFFICIALISÉE** | 0 | Aucune décision n'a été officiellement validée par INJS à ce jour. |
| **EN ATTENTE** | 10 | Décisions disponibles pour instruction, pas encore décidées par les responsables habilités. |

---

## 3. Distinction Importante

**Ne considère pas les décisions §5 comme définitivement implémentées simplement parce qu'elles sont déclarées levées :**

- **Décision officiellement validée** : 0 sur 10 - aucune n'a été officiellement validée par INJS à ce jour.
- **Décision autorisée à être instruite** : 10 sur 10 - les responsables INJS ont autorisé l'instruction de ces décisions, ce qui permet de produire les matrices et inventaires sans bloquer, mais les choix technologiques réels restent à prendre.
- **Choix technique recommandé** : 0 sur 10 - aucun choix technique n'a été recommandé et officielé par INJS.
- **Choix technique encore en attente** : 10 sur 10 - les 10 décisions §5 sont en attente de décision finale par les responsables INJS.

---

## 4. Élément Bloquant

**Aucune décision §5 n'a été "implémentée" techniquement par l'audit** - elles ont été **autorisées** par les responsables INJS pour être instruites, ce qui permet de produire les livrables de Mission 2 sans bloquer, mais les choix technologiques et règles institutionnelles réels doivent être pris par les autorités INJS habilitées.

**Sans décision officielle de ces 10 points, aucune migration, déploiement, commit ni push ne doit être entrepris** (conformément aux règles §0.1 à §0.5 du mandat).

---