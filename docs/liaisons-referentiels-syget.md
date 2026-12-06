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

## Réserves

- Le lien « Source » pointe vers la route native `/referentiels` (navigation inter-hubs complète) ;
  le badge réciproque pointe vers `/syget/parametrage#<ancre>` (hub SYGET, défilement automatique).
- Aucune synchronisation de données n'est ajoutée par ce contrat : il documente et rend
  navigable la provenance. Les mécanismes d'alimentation existants (imports officiel INJS,
  synchronisations) restent inchangés.
