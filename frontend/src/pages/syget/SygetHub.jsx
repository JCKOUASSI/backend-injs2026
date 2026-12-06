import { useEffect, useMemo, useState } from 'react'
import { Link, useLocation, useSearchParams } from 'react-router-dom'
import { useAuth } from '../../context/AuthContext'
import sygetApi from '../../services/syget'
import FenetreSyget from './FenetreSyget'

/**
 * Hub SYGET — module natif d'INJS LMD (étape A2, architecture validée
 * « Django moteur + React navigation »).
 *
 * Intégration native, comme les hubs Présences QR et Scolarité :
 *  - rendu DANS le `<Layout>` institutionnel (App.jsx) : sidebar unique issue
 *    d'`arborescence.js`, fil d'Ariane, topbar INJS LMD — AUCUNE barre de
 *    navigation SYGET indépendante ;
 *  - fenêtres SYGET affichées en **fragments Django injectés dans le DOM**
 *    (`FenetreSyget`, proxy `/syget-app/` + en-tête X-INJS-LMD-FRAGMENT) :
 *    aucune iframe ;
 *  - authentification unique : SSO transparent du proxy (X-INJS-LMD-USER),
 *    permissions contrôlées côté serveur (RBAC epdtinjs) ;
 *  - navigation interne des fragments (liens, formulaires, 302) interceptée,
 *    historique navigateur synchronisé via `?chemin=`.
 *
 * Mode hybride (arbitrage client) : panneaux natifs INJS LMD sous la fenêtre
 * Administration (registre Interop + file Outbox Présences QR), seules données
 * dont INJS LMD est propriétaire ; sélecteurs natifs pour les pages SYGET
 * contextuelles (groupes d'une formation, planning d'un groupe).
 *
 * Réserve documentée (rapport A1 §3) : les écrans Django/Unfold sous
 * `/admin/` (324 routes) ne sont pas rendus en fragment — le tableau de bord
 * Administration SYGET l'est ; les modèles s'ouvrent dans un onglet dédié
 * via la page SYGET complète (SSO conservé, aucune seconde connexion).
 */
const MODULES = [
  {
    id: 'accueil',
    libelle: 'Accueil',
    icone: 'bi-house-door',
    sousVues: [{ id: 'tableau', libelle: 'Tableau de bord', type: 'fenetre', chemin: '/syget-app/accueil/' }],
  },
  {
    id: 'formations',
    libelle: 'Formations',
    icone: 'bi-journal-bookmark',
    sousVues: [
      { id: 'programme', libelle: 'Programme & Formations', type: 'fenetre', chemin: '/syget-app/formations/' },
      {
        id: 'groupes',
        libelle: 'Groupes pédagogiques',
        type: 'selecteur',
        ressource: 'formations',
        libelleVide: 'Aucune formation SYGET reçue pour l’instant (registre Interop).',
        prefixe: '/syget-app/groupes/formation/',
        suffixe: '/',
      },
      {
        id: 'planning',
        libelle: 'Planning des séances',
        type: 'selecteur',
        ressource: 'groupes',
        libelleVide: 'Aucun groupe SYGET reçu pour l’instant (registre Interop).',
        prefixe: '/syget-app/seances/groupe/',
        suffixe: '/',
      },
      { id: 'chevauchements', libelle: 'Chevauchements & Audit', type: 'fenetre', chemin: '/syget-app/seances/chevauchements/' },
    ],
  },
  {
    id: 'auditeurs',
    libelle: 'Auditeurs',
    icone: 'bi-people',
    sousVues: [
      { id: 'repertoire', libelle: 'Répertoire des auditeurs', type: 'fenetre', chemin: '/syget-app/auditeurs/' },
      { id: 'import', libelle: 'Importer des étudiants', type: 'fenetre', chemin: '/syget-app/auditeurs/import/' },
    ],
  },
  {
    id: 'formateurs',
    libelle: 'Formateurs',
    icone: 'bi-person-badge',
    sousVues: [
      { id: 'referentiel', libelle: 'Référentiel des formateurs', type: 'fenetre', chemin: '/syget-app/formations/formateurs/' },
      { id: 'import', libelle: 'Importer des enseignants', type: 'fenetre', chemin: '/syget-app/formations/formateurs/import/' },
    ],
  },
  {
    id: 'parametrage',
    libelle: 'Paramétrage',
    icone: 'bi-sliders',
    sousVues: [
      // Capture de référence (2026-12-06) : la fenêtre Paramétrage montre
      // TOUTES les sections empilées — une seule entrée, page complète,
      // AUCUNE pill de sous-vue (demande utilisateur 09:09). Les pages
      // INJS-LMD restent accessibles par les boutons d'en-tête du fragment.
      { id: 'parametres', libelle: 'Paramétrage & référentiels', type: 'fenetre', chemin: '/syget-app/parametrage/' },
    ],
  },
  {
    id: 'simulation',
    libelle: 'Simulation',
    icone: 'bi-calculator',
    sousVues: [{ id: 'simulateur', libelle: 'Simulateur de dimensionnement', type: 'fenetre', chemin: '/syget-app/simulation/' }],
  },
  {
    id: 'administration',
    libelle: 'Administration',
    icone: 'bi-shield-lock',
    sousVues: [{ id: 'volumetrie', libelle: 'Volumétrie & modèles SYGET', type: 'fenetre', chemin: '/syget-app/admin/' }],
  },
  // Pied de barre latérale SYGET (captures) : page réelle hors navigation
  // epdtinjs, portée par le hub pour ne perdre aucun accès.
  {
    id: 'livrables',
    libelle: 'Télécharger Livrables',
    icone: 'bi-cloud-arrow-down',
    sousVues: [{ id: 'livrables', libelle: 'Télécharger Livrables', type: 'fenetre', chemin: '/syget-app/livrables/' }],
  },
]

/** Chemins historiques renommés : /syget/etudiants → Auditeurs, etc. */
const ALIAS = { etudiants: 'auditeurs', enseignants: 'formateurs' }

/**
 * Normalise une réponse d'API en liste : enveloppe du helper `api`
 * (`{ data, status }`), pagination DRF (`results`), clés de payload
 * (`seances`, `evenements`, `formations`, `groupes`…) ou liste brute.
 * Retourne TOUJOURS un tableau — un payload inattendu ne peut plus faire
 * planter un `.map` (régression « Administration » : t.map is not a function).
 */
const commeListe = (x) => {
  const candidats = [
    x,
    x?.seances,
    x?.evenements,
    x?.formations,
    x?.groupes,
    x?.results,
    x?.data,
    x?.data?.seances,
    x?.data?.evenements,
    x?.data?.formations,
    x?.data?.groupes,
    x?.data?.results,
  ]
  for (const c of candidats) if (Array.isArray(c)) return c
  return []
}

/** URL de la fenêtre : query SSO avant l'ancre d'onglet, jamais l'inverse. */
function srcFenetre(sousVue, utilisateur) {
  const query = utilisateur ? `?injs_user=${encodeURIComponent(utilisateur)}` : ''
  const ancre = sousVue.ancre ? `#${sousVue.ancre}` : ''
  return `${sousVue.chemin}${query}${ancre}`
}

function PanneauRegistre() {
  const [seances, setSeances] = useState(null)
  const [erreur, setErreur] = useState('')
  const [enCours, setEnCours] = useState('')

  const charger = () => {
    setErreur('')
    sygetApi
      .getInteropSeances()
      .then((r) => setSeances(commeListe(r)))
      .catch(() => setErreur('Registre Interop injoignable.'))
  }
  useEffect(charger, [])

  const depublier = (seance) => {
    const motif = window.prompt(`Motif de dépublication de la séance ${seance.seance_uuid} ?`, '')
    if (motif === null) return
    setEnCours(seance.seance_uuid)
    sygetApi
      .depublierSeance(seance.seance_uuid, motif)
      .then(charger)
      .catch(() => setErreur('Dépublication refusée par le backend.'))
      .finally(() => setEnCours(''))
  }

  return (
    <div className="card shadow-sm mt-3">
      <div className="card-header bg-white d-flex justify-content-between align-items-center py-2 px-3">
        <strong className="small mb-0">Séances SYGET publiées, reçues par INJS LMD</strong>
        <button type="button" className="btn btn-sm btn-outline-secondary" onClick={charger}>
          <i className="bi bi-arrow-clockwise me-1" aria-hidden="true"></i>Actualiser
        </button>
      </div>
      <div className="card-body p-0">
        {erreur && <div className="alert alert-danger mb-0 rounded-0">{erreur}</div>}
        {seances === null && !erreur && <div className="p-3 text-muted small">Chargement du registre…</div>}
        {seances !== null && (
          <div className="table-responsive">
            <table className="table table-sm table-hover align-middle mb-0 small">
              <thead className="table-light">
                <tr>
                  <th className="ps-3">Formation</th>
                  <th>Module</th>
                  <th>Programmation</th>
                  <th>Enseignant</th>
                  <th>Version</th>
                  <th>Statut</th>
                  <th>État pointage</th>
                  <th className="pe-3 text-end">Action</th>
                </tr>
              </thead>
              <tbody>
                {seances.map((s) => (
                  <tr key={s.seance_uuid}>
                    <td className="ps-3">{s.contexte_academique?.formation?.intitule ?? '—'}</td>
                    <td>{s.contexte_academique?.module?.titre ?? '—'}</td>
                    <td>
                      {s.programmation?.date ?? '—'} {s.programmation?.heure_debut}–{s.programmation?.heure_fin}
                    </td>
                    <td>{[s.enseignant?.nom, s.enseignant?.prenom].filter(Boolean).join(' ') || '—'}</td>
                    <td>v{s.version}</td>
                    <td>
                      <span className="badge text-bg-light border">{s.statut}</span>
                    </td>
                    <td>{s.etat_pointage || '—'}</td>
                    <td className="pe-3 text-end">
                      <button
                        type="button"
                        className="btn btn-sm btn-outline-danger"
                        disabled={enCours === s.seance_uuid || s.statut === 'DEPUBLIEE'}
                        onClick={() => depublier(s)}
                      >
                        {enCours === s.seance_uuid ? '…' : 'Dépublier'}
                      </button>
                    </td>
                  </tr>
                ))}
                {seances.length === 0 && (
                  <tr>
                    <td colSpan={8} className="ps-3 py-3 text-muted">
                      Aucune séance SYGET publiée reçue pour l’instant.
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  )
}

function PanneauOutbox() {
  const [evenements, setEvenements] = useState(null)
  const [tout, setTout] = useState(false)
  const [erreur, setErreur] = useState('')
  const [enCours, setEnCours] = useState('')

  const charger = (nonConsommes) => {
    setErreur('')
    sygetApi
      .getOutboxEvents(nonConsommes)
      .then((r) => setEvenements(commeListe(r)))
      .catch(() => setErreur('File Outbox injoignable.'))
  }
  useEffect(() => {
    charger(!tout)
  }, [tout])

  const acquitter = (ev) => {
    setEnCours(ev.event_uuid)
    sygetApi
      .acquitterEvent(ev.event_uuid)
      .then(() => charger(!tout))
      .catch(() => setErreur('Acquittement refusé par le backend.'))
      .finally(() => setEnCours(''))
  }

  return (
    <div className="card shadow-sm mt-3">
      <div className="card-header bg-white d-flex justify-content-between align-items-center py-2 px-3">
        <strong className="small mb-0">Événements SYGET en attente de consommation Présences QR</strong>
        <div className="d-flex gap-2 align-items-center">
          <label className="small text-muted mb-0 d-flex gap-1 align-items-center">
            <input type="checkbox" checked={tout} onChange={(e) => setTout(e.target.checked)} />
            y compris acquittés
          </label>
          <button type="button" className="btn btn-sm btn-outline-secondary" onClick={() => charger(!tout)}>
            <i className="bi bi-arrow-clockwise me-1" aria-hidden="true"></i>Actualiser
          </button>
        </div>
      </div>
      <div className="card-body p-0">
        {erreur && <div className="alert alert-danger mb-0 rounded-0">{erreur}</div>}
        {evenements === null && !erreur && <div className="p-3 text-muted small">Chargement de la file…</div>}
        {evenements !== null && (
          <div className="table-responsive">
            <table className="table table-sm table-hover align-middle mb-0 small">
              <thead className="table-light">
                <tr>
                  <th className="ps-3">Type</th>
                  <th>Séance</th>
                  <th>Version</th>
                  <th>Livraison</th>
                  <th>Tentatives</th>
                  <th>Consommé</th>
                  <th>Reçu le</th>
                  <th className="pe-3 text-end">Action</th>
                </tr>
              </thead>
              <tbody>
                {evenements.map((ev) => (
                  <tr key={ev.event_uuid}>
                    <td className="ps-3">
                      <span className="badge text-bg-light border">{ev.event_type}</span>
                    </td>
                    <td className="text-muted">{ev.registre_uuid ?? '—'}</td>
                    <td>v{ev.seance_version}</td>
                    <td>{ev.statut_livraison}</td>
                    <td>{ev.tentatives}</td>
                    <td>{ev.consomme_par_pull ? 'oui' : 'non'}</td>
                    <td>{String(ev.created_at ?? '').replace('T', ' ').slice(0, 16)}</td>
                    <td className="pe-3 text-end">
                      <button
                        type="button"
                        className="btn btn-sm btn-outline-primary"
                        disabled={enCours === ev.event_uuid || ev.consomme_par_pull}
                        onClick={() => acquitter(ev)}
                      >
                        {enCours === ev.event_uuid ? '…' : 'Acquitter'}
                      </button>
                    </td>
                  </tr>
                ))}
                {evenements.length === 0 && (
                  <tr>
                    <td colSpan={8} className="ps-3 py-3 text-muted">
                      File vide : aucun événement en attente.
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  )
}

function SelecteurFenetre({ sousVue, utilisateur, onNavigue, chemin, onChoix, ancre }) {
  const [elements, setElements] = useState(null)
  const [choix, setChoix] = useState(null)
  const [erreur, setErreur] = useState('')

  useEffect(() => {
    setElements(null)
    setChoix(null)
    const appel = sousVue.ressource === 'formations' ? sygetApi.getFormations : sygetApi.getGroupes
    appel()
      .then((r) => {
        const liste = commeListe(r)
        setElements(liste)
        setChoix(liste[0] ?? null)
        if (liste[0]) onChoix?.(`${sousVue.prefixe}${liste[0].id}${sousVue.suffixe}`)
      })
      .catch(() => setErreur('Registre SYGET injoignable.'))
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [sousVue.ressource])

  const libelle = (e) =>
    sousVue.ressource === 'formations'
      ? e.intitule ?? `Formation ${e.id}`
      : `${e.nom}${e.formation_intitule ? ` — ${e.formation_intitule}` : ''}`

  // Chemin affiché : navigation interne (?chemin=) ou page du sélecteur choisi.
  const cheminDefaut = choix ? `${sousVue.prefixe}${choix.id}${sousVue.suffixe}` : ''
  const cheminFenetre = chemin || cheminDefaut

  return (
    <div className="d-flex flex-column gap-2" style={{ flex: 1, minHeight: 0 }}>
      <div className="d-flex flex-wrap gap-2 align-items-center mb-2">
        <span className="small text-muted fw-semibold">
          {sousVue.ressource === 'formations' ? 'Formation :' : 'Groupe :'}
        </span>
        {erreur && <span className="small text-danger">{erreur}</span>}
        {elements === null && !erreur && <span className="small text-muted">Chargement…</span>}
        {elements?.map((e) => (
          <button
            key={e.id}
            type="button"
            className={`btn btn-sm rounded-pill ${choix?.id === e.id ? 'btn-primary' : 'btn-light border'}`}
            onClick={() => {
              setChoix(e)
              onChoix?.(`${sousVue.prefixe}${e.id}${sousVue.suffixe}`)
            }}
          >
            {libelle(e)}
          </button>
        ))}
        {elements?.length === 0 && <span className="small text-muted">{sousVue.libelleVide}</span>}
      </div>
      {choix && (
        <FenetreSyget
          chemin={cheminFenetre}
          utilisateur={utilisateur}
          onNavigue={onNavigue}
          ancre={ancre}
        />
      )}
    </div>
  )
}

/**
 * Barre de tête de fenêtre SYGET — retour explicite au hub et au menu du
 * module (demande utilisateur : aucun bouton « retour » n'existait dans les
 * fenêtres connexes, ex. Formations).
 *  - « Hub SYGET » : retour au hub /syget (tous modules) ;
 *  - « Retour au menu <Module> » : réinitialise la navigation interne du
 *    fragment (?chemin=) vers la page d'entrée de la sous-vue active —
 *    visible dès que l'utilisateur s'est éloigné de cette page d'entrée.
 */
function BarreFenetreSyget({ moduleLibelle, cheminCourant, cheminEntree, onRetourMenu }) {
  const loinDeEntree = Boolean(cheminCourant) && cheminCourant !== cheminEntree
  return (
    <div className="d-flex flex-wrap align-items-center gap-2 syget-fenetre-barre">
      <Link to="/syget" className="btn btn-sm btn-outline-secondary rounded-pill">
        <i className="bi bi-arrow-left me-1" aria-hidden="true"></i>
        Hub SYGET
      </Link>
      {loinDeEntree && (
        <button type="button" className="btn btn-sm btn-outline-primary rounded-pill" onClick={onRetourMenu}>
          <i className="bi bi-list-ul me-1" aria-hidden="true"></i>
          Retour au menu {moduleLibelle}
        </button>
      )}
    </div>
  )
}

export default function SygetHub({ ongletInitial = 'accueil' }) {
  const location = useLocation()
  const [searchParams, setSearchParams] = useSearchParams()
  const { user } = useAuth()

  const moduleActif = useMemo(() => {
    const brut = location.pathname.replace(/^\/syget\/?/, '').split('/')[0]
    const seg = ALIAS[brut] ?? brut
    if (MODULES.some((m) => m.id === seg)) return seg
    const tab = ALIAS[searchParams.get('tab')] ?? searchParams.get('tab')
    if (MODULES.some((m) => m.id === tab)) return tab
    const initial = ALIAS[ongletInitial] ?? ongletInitial
    if (MODULES.some((m) => m.id === initial)) return initial
    return 'accueil'
  }, [location.pathname, searchParams, ongletInitial])

  const moduleCourant = MODULES.find((m) => m.id === moduleActif)

  const sousVueActive = useMemo(() => {
    const demande = searchParams.get('sous')
    return moduleCourant.sousVues.find((s) => s.id === demande) ?? moduleCourant.sousVues[0]
  }, [moduleCourant, searchParams])

  // Chemin SYGET courant : navigation interne du fragment (?chemin=) ou, à
  // défaut, la fenêtre de la sous-vue active. ?chemin= porte l'historique
  // navigateur (arrière/avant) de la navigation dans les fenêtres SYGET.
  const cheminFragment = useMemo(() => {
    const demande = searchParams.get('chemin')
    if (demande && demande.startsWith('/syget-app/')) return demande
    return srcFenetre(sousVueActive, '')
  }, [searchParams, sousVueActive])

  const majParametres = (modifs, { remplacer = false } = {}) => {
    const params = new URLSearchParams(searchParams)
    for (const [cle, valeur] of Object.entries(modifs)) {
      if (valeur === null) params.delete(cle)
      else params.set(cle, valeur)
    }
    setSearchParams(params, { replace: remplacer })
  }

  const changerSousVue = (id) =>
    majParametres({ sous: id === moduleCourant.sousVues[0].id ? null : id, tab: null, chemin: null })

  // Navigation interne d'un fragment → URL React (replace : l'historique des
  // pas-à-pas SYGET ne sature pas la pile ; arrière = fenêtre précédente).
  const onNavigue = (urlEffective) => majParametres({ chemin: urlEffective }, { remplacer: true })

  const utilisateur = (user?.username || '').trim()
  const avecPanneaux = moduleCourant.id === 'administration'
  // Ancre d'arrivée (ex. badge « Alimente SYGET » du Tableau de bord
  // Référentiels : /syget/parametrage#types-formation).
  const ancreUrl = location.hash?.startsWith('#') ? location.hash : ''

  return (
    <div className="d-flex flex-column gap-2" style={{ minHeight: 0 }}>
      <div className="d-flex flex-wrap align-items-center gap-2">
        <h1 className="h5 fw-bold mb-0" style={{ color: '#0a2540' }}>
          <i className={`bi ${moduleCourant.icone} me-2`} aria-hidden="true"></i>
          {moduleCourant.libelle}
        </h1>
        <span style={{ flex: 1 }} />
        {avecPanneaux && (
          <a
            className="btn btn-sm btn-outline-secondary rounded-pill"
            href={`/syget-app/admin/${utilisateur ? `?injs_user=${encodeURIComponent(utilisateur)}` : ''}`}
            target="_blank"
            rel="noreferrer"
            title="Écrans Django/Unfold : page SYGET complète dans un onglet dédié (réserve documentée A1 §3)"
          >
            <i className="bi bi-box-arrow-up-right me-1" aria-hidden="true"></i>
            Admin Django (onglet)
          </a>
        )}
      </div>

      {moduleCourant.sousVues.length > 1 && (
        <div role="tablist" aria-label={`Sous-vues du module ${moduleCourant.libelle}`} className="d-flex flex-wrap gap-1">
          {moduleCourant.sousVues.map((s) => (
            <button
              key={s.id}
              type="button"
              role="tab"
              aria-selected={s.id === sousVueActive.id}
              className={`btn btn-sm rounded-pill ${s.id === sousVueActive.id ? 'btn-primary' : 'btn-light border'}`}
              onClick={() => changerSousVue(s.id)}
            >
              {s.libelle}
            </button>
          ))}
        </div>
      )}

      <BarreFenetreSyget
        moduleLibelle={moduleCourant.libelle}
        cheminCourant={cheminFragment}
        cheminEntree={srcFenetre(sousVueActive, '')}
        onRetourMenu={() => majParametres({ chemin: null })}
      />
      {sousVueActive.type === 'fenetre' && (
        <FenetreSyget
          key={cheminFragment}
          chemin={cheminFragment}
          utilisateur={utilisateur}
          onNavigue={onNavigue}
          ancre={ancreUrl}
        />
      )}
      {sousVueActive.type === 'selecteur' && (
        <SelecteurFenetre
          key={sousVueActive.id}
          sousVue={sousVueActive}
          utilisateur={utilisateur}
          onNavigue={onNavigue}
          chemin={searchParams.get('chemin')}
          onChoix={(c) => majParametres({ chemin: c })}
          ancre={ancreUrl}
        />
      )}

      {avecPanneaux && (
        <div style={{ maxWidth: 1440 }}>
          <h2 className="h6 fw-bold mt-3 mb-0" style={{ color: '#0a2540' }}>
            <i className="bi bi-plug-fill me-2" aria-hidden="true"></i>
            Interopérabilité INJS LMD ↔ SYGET (données propriétaires INJS LMD)
          </h2>
          <PanneauRegistre />
          <PanneauOutbox />
        </div>
      )}
    </div>
  )
}

export { MODULES as MODULES_SYGET, srcFenetre }
