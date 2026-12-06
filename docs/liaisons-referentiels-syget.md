# Liaisons Référentiels ⇄ Paramétrage SYGET

Statut : contrat vivant, implémenté des deux côtés (commits `d89eddc` + suivant).

## Principe

Dans le hub INJS LMD, **toutes les données nécessaires au module « Paramétrage » du hub
SYGET proviennent du module « Tableau de bord » du hub « Référentiels »**. Chaque section
du Paramétrage SYGET est donc *liée* à une entrée du Tableau de bord : le registre backend
(`backend/referentiels/registre.py`, clé `liaison_syget`) est l'unique source de vérité du
couplage ; l'API `/api/referentiels/tableau-de-bord/` l'expose ; le Tableau de bord affiche un
badge **« Alimente SYGET › Paramétrage › <section> »** (lien vers `/syget/parametrage#<ancre>`) ;
en miroir, chaque section du Paramétrage SYGET affiche une pill
**« Source : Référentiels › Tableau de bord › <entrée> »** (lien vers `/referentiels`).
L'arrivée par badge défile jusqu'à la section ciblée (ancre injectée dans le fragment).

## Contrat (8 liaisons, 7 sections)

| Section du Paramétrage SYGET (ancre)          | Entrée du Tableau de bord Référentiels (slug) |
|-----------------------------------------------|-----------------------------------------------|
| Types de formation (`#types-formation`)       | Types de formation (`types-formation`)         |
| Modules (`#modules`)                          | Modules officiels (`modules-officiels`)        |
| Niveaux académiques (`#niveaux-academiques`)  | Niveaux (`niveaux`)                            |
| Semestres (`#semestres`)                      | Semestres (`semestres`)                        |
| Volume (`#volumes`)                           | Volumes horaires (modélisation) (`volumes-modules`) |
| Vagues (`#vagues`)                            | Vagues (`vagues`)                              |
| Lieux pédagogiques (`#lieux-pedagogiques`)    | Bâtiments (`batiments`) **et** Salles et espaces (`salles`) |

## Implémentations

- **Backend INJS LMD** : `registre.py` → `liaison_syget={'section', 'ancre'}` sur les 8 entrées ;
  `TableauDeBordReferentielsView` étale déjà chaque clé du registre dans le payload.
  Test : `referentiels/tests/test_liaisons_syget.py` (registre + API).
- **Frontend INJS LMD** : `TableauDeBordReferentiels.jsx` → badge-lien par carte déclarée
  (`.ref-carte-liaison`) ; test `LiaisonsSygetReferentiels.test.jsx`.
- **SYGET (epdtinjs)** : `parametrage/index.html` → pill `_liaison_referentiels.html` dans les
  7 sections (8 pills) + ancres `#vagues`, `#semestres`, `#volumes` ajoutées ;
  test `TestFenetreParametrageSectionsEmpilees::test_pills_de_provenance_referentiels`.
- **Navigation inter-hubs** : `SygetHub` transmet `location.hash` à `FenetreSyget` (prop `ancre`),
  qui défile vers la cible après injection (une seule fois) ; tests `SygetHub.test.jsx`
  et `FenetreSyget.test.jsx`.

## Remplissage effectif du Paramétrage

Le contrat n'est pas seulement déclaratif : les données du Tableau de bord **remplissent**
réellement les sections du Paramétrage SYGET.

**Sens du flux** : INJS LMD (source des référentiels) → SYGET (consommateur). Le client de poussée
ouvre une session SSO interne (`X-INJS-LMD-USER`) puis relaie cookie et CSRF ; l'API cible accepte
aussi `Authorization: Bearer` / `X-Interop-Token` pour un client de service configuré avec
`SYGET_INTEROP_API_TOKEN`. Le déclenchement côté INJS LMD est réservé aux rôles de gestion des
référentiels (`ReferentielPermission`) ; la lecture de l'état reste disponible à tout compte authentifié.

| Étape | Emplacement |
|---|---|
| Collecte des 8 liaisons depuis les modèles du Tableau de bord | `backend/syget/push_parametrage.py` → `collecter_payload_parametrage()` |
| Poussoir HTTP (session SSO + relais CSRF, best-effort) | `pousser_parametrage_vers_syget()`, `etat_liaisons_parametrage()` |
| API déclencheur (hub Référentiels) | `POST /api/syget/parametrage/sync/` (`SygetParametrageSyncView`), `GET` = état |
| Commande | `python manage.py pousser_parametrage_syget [--slugs …] [--utilisateur …]` |
| Ingestion SYGET | `POST /api/interop/parametrage/referentiels/` (`InteropParametrageReferentielsAPIView`), `GET` = état |
| Upserts idempotents | `epdtinjs/apps/injs_lmd/services/sync_parametrage.py` |
| Déclencheur utilisateur | bouton « Alimenter le Paramétrage SYGET » du Tableau de bord (bilan par section) |

**Cibles SYGET** : `referentiels.TypeFormation`, `referentiels.Module` (+ `Specialite` à la création
seulement), `injs_lmd.NiveauRef`, `injs_lmd.SemestreRef`, `injs_lmd.VolumeHoraireModuleRef`
(nouveau miroir des volumes horaires, affiché dans la section « Volume »), `parametrage.Vague`,
`parametrage.Batiment` (+ `Site`), `parametrage.Salle`.

**Règles non destructives** : aucune suppression, aucune désactivation ; les champs non sourcés ne
sont jamais réécrits (ex. `actif` d'une valeur existante, spécialité d'un module déjà configuré,
volumes des associations module/type) ; une valeur trop longue pour le modèle SYGET est rejetée et
motivée plutôt que tronquée (la troncature fusionnerait deux valeurs distinctes) ; chaque valeur
écrite est tracée dans `ExternalEntityMapping` (`source_system=INJS_LMD`, `metadata.liaison`,
`metadata.injs_ids` quand plusieurs valeurs INJS correspondent à une même valeur SYGET).

**Provenance visible** : chaque section du Paramétrage affiche le nombre de valeurs synchronisées
(pill « Source : Référentiels › Tableau de bord › … ») et la section « Volume » liste les volumes
horaires publiés par le référentiel (CM / TD / TP / stage / total).

**Bilan du remplissage effectué sur l'environnement de démonstration** (payload de 491 valeurs) :
387 valeurs créées, 15 mises à jour, 0 écartée ; rejeu = 491 inchangées (idempotent). Effectifs
après remplissage : 6 types de formation, 363 modules, 8 niveaux, 16 semestres, 51 volumes
horaires, 8 vagues, 19 bâtiments, 172 salles.

## Réserves

- Le lien « Source » pointe vers la route native `/referentiels` (navigation inter-hubs complète) ;
  le badge réciproque pointe vers `/syget/parametrage#<ancre>` (hub SYGET, défilement automatique).
- Le remplissage est déclenché explicitement (bouton, API ou commande) : aucun écriture n'a lieu
  sur un simple affichage du Paramétrage. Les mécanismes d'alimentation existants (import du
  référentiel officiel INJS, synchronisations Présences QR) restent inchangés et cohabitent :
  la synchronisation référentiels n'écrase jamais leurs résultats.
