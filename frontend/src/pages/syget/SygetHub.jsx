import { useEffect, useMemo, useState } from 'react'
import { Link, useLocation, useSearchParams } from 'react-router-dom'
import { useAuth } from '../../context/AuthContext'
import sygetApi from '../../services/syget'

/**
 * Hub SYGET hybride — aligné sur les 7 modules exacts de SYGET-INJS.
 *
 * Chaque module reprend la barre latérale de l'application SYGET (captures de
 * référence) ; ses sous-vues affichent :
 *
 * 1. **la fenêtre SYGET réelle** chaque fois qu'epdtinjs est propriétaire de la
 *    page : iframe ouverte via le proxy `/syget-app/` en SSO transparent
 *    (`injs_user`), sans barre de navigation (CSS injecté par le proxy) ;
 * 2. **un panneau natif INJS LMD** chaque fois que la donnée appartient à
 *    INJS LMD : registre Interop des séances publiées (dépublication) et file
 *    Outbox Présences QR (acquittement), servis par `/api/interop/*` ;
 * 3. **un sélecteur natif + fenêtre** pour les pages SYGET contextuelles
 *    (groupes d'une formation, planning d'un groupe) qui exigent un
 *    identifiant : la liste vient du registre SYGET du backend, la fenêtre
 *    réelle s'ouvre pour l'élément choisi.
 *
 * Les onglets du paramétrage SYGET (`#pane-*`) sont exposés comme sous-vues :
 * l'ancre est placée APRÈS la query SSO pour rester valide côté epdtinjs.
 */
const MODULES = [
  {
    id: 'accueil',
    libelle: 'Accueil',
    icone: 'bi-house-door',
    sousVues: [
      { id: 'tableau', libelle: 'Tableau de bord', type: 'fenetre', chemin: '/syget-app/accueil/' },
      // Pied de barre latérale SYGET (captures) : préservé en sous-vue pour ne
      // perdre aucun accès, sans ajouter un 8e module aux 7 exacts.
      { id: 'livrables', libelle: 'Télécharger Livrables', type: 'fenetre', chemin: '/syget-app/livrables/' },
    ],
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
      { id: 'parametres', libelle: '1. Paramètres Planning', type: 'fenetre', chemin: '/syget-app/parametrage/', ancre: 'pane-parametres' },
      { id: 'lieux', libelle: '2. Sites, Bâtiments & Salles', type: 'fenetre', chemin: '/syget-app/parametrage/', ancre: 'pane-lieux' },
      { id: 'referentiels', libelle: '3. Grades, Vagues & Jours fériés', type: 'fenetre', chemin: '/syget-app/parametrage/', ancre: 'pane-referentiels' },
      { id: 'modules', libelle: '4. Modules & Volumes', type: 'fenetre', chemin: '/syget-app/parametrage/', ancre: 'pane-modules' },
      { id: 'referentiel-injs', libelle: 'Référentiels INJS-LMD & Géofence', type: 'fenetre', chemin: '/syget-app/injs-lmd/referentiel/' },
      { id: 'synchronisation', libelle: 'Synchronisation Présences QR', type: 'fenetre', chemin: '/syget-app/injs-lmd/synchronisation/' },
    ],
  },
  {
    id: 'simulation',
    libelle: 'Simulation',
    icone: 'bi-calculator',
    sousVues: [
      { id: 'simulateur', libelle: 'Simulateur de dimensionnement', type: 'fenetre', chemin: '/syget-app/simulation/' },
    ],
  },
  {
    id: 'administration',
    libelle: 'Administration',
    icone: 'bi-shield-lock',
    sousVues: [
      { id: 'volumetrie', libelle: 'Volumétrie & modèles SYGET', type: 'fenetre', chemin: '/syget-app/admin/' },
      { id: 'registre', libelle: 'Registre Interop des séances publiées', type: 'natif-registre' },
      { id: 'outbox', libelle: 'File Outbox Présences QR', type: 'natif-outbox' },
    ],
  },
]

/** Accès directs aux autres fonctionnalités INJS LMD depuis le hub SYGET. */
const ACCES_DIRECTS = [
  { to: '/presences', icone: 'bi-qr-code', libelle: 'Présences QR' },
  { to: '/presences/poste', icone: 'bi-phone', libelle: 'Poste de badgeage' },
  { to: '/edt', icone: 'bi-calendar3', libelle: 'Emplois du temps' },
  { to: '/scolarite', icone: 'bi-mortarboard', libelle: 'Scolarité' },
  { to: '/get-injs-app', icone: 'bi-grid-1x2', libelle: 'GET INJS APP' },
]

/** normalise une réponse paginée ou liste brute */
const commeListe = (x) => (Array.isArray(x) ? x : x?.results ?? x?.data?.results ?? x?.data ?? [])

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
      .then((r) => setSeances(commeListe(r?.seances ?? r)))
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
      .then((r) => setEvenements(commeListe(r?.evenements ?? r)))
      .catch(() => setErreur('File Outbox injoignable.'))
  }
  useEffect(() => charger(!tout), [tout])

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

function SelecteurFenetre({ sousVue, utilisateur }) {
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
      })
      .catch(() => setErreur('Registre SYGET injoignable.'))
  }, [sousVue.ressource])

  const libelle = (e) =>
    sousVue.ressource === 'formations'
      ? e.intitule ?? `Formation ${e.id}`
      : `${e.nom}${e.formation_intitule ? ` — ${e.formation_intitule}` : ''}`

  return (
    <div className="d-flex flex-column gap-2 mt-3" style={{ flex: 1, minHeight: 0 }}>
      <div className="d-flex flex-wrap gap-2 align-items-center">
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
            onClick={() => setChoix(e)}
          >
            {libelle(e)}
          </button>
        ))}
        {elements?.length === 0 && <span className="small text-muted">{sousVue.libelleVide}</span>}
      </div>
      {choix && (
        <iframe
          key={`${sousVue.prefixe}${choix.id}${sousVue.suffixe}${utilisateur ?? ''}`}
          src={`${sousVue.prefixe}${choix.id}${sousVue.suffixe}${utilisateur ? `?injs_user=${encodeURIComponent(utilisateur)}` : ''}`}
          title={`SYGET — ${sousVue.libelle} — ${libelle(choix)}`}
          style={{ width: '100%', flex: 1, border: 'none', display: 'block', background: '#f4f7fa' }}
        />
      )}
    </div>
  )
}

export default function SygetHub({ ongletInitial = 'accueil' }) {
  const location = useLocation()
  const [searchParams, setSearchParams] = useSearchParams()
  const { user } = useAuth()

  const moduleActif = useMemo(() => {
    // Chemins historiques renommés : /syget/etudiants → Auditeurs, etc.
    const ALIAS = { etudiants: 'auditeurs', enseignants: 'formateurs' }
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
    return (
      moduleCourant.sousVues.find((s) => s.id === demande) ?? moduleCourant.sousVues[0]
    )
  }, [moduleCourant, searchParams])

  const changerSousVue = (id) => {
    const params = new URLSearchParams()
    if (moduleActif !== 'accueil') params.set('tab', moduleActif)
    if (id !== moduleCourant.sousVues[0].id) params.set('sous', id)
    setSearchParams(params, { replace: true })
  }

  const utilisateur = (user?.username || '').trim()

  return (
    <div style={{ display: 'flex', flexDirection: 'column', height: 'calc(100vh - 64px)', background: '#f4f7fa' }}>
      <nav
        aria-label="Accès directs INJS LMD depuis SYGET"
        style={{
          display: 'flex', flexWrap: 'wrap', alignItems: 'center', gap: 8,
          padding: '8px 12px', background: '#fff', borderBottom: '1px solid #e3edf7',
        }}
      >
        <span style={{ fontWeight: 700, fontSize: 13, color: '#0A2A5C', marginRight: 4 }}>
          <i className="bi bi-calendar2-check me-1" aria-hidden="true"></i>SYGET
        </span>
        {user?.username && (
          <span className="hub-badge is-green" title="Connexion automatique SYGET (SSO)">
            <i className="bi bi-person-check me-1" aria-hidden="true"></i>{user.username} · sans connexion
          </span>
        )}
        <span style={{ flex: 1 }} />
        {ACCES_DIRECTS.map((a) => (
          <Link key={a.to} to={a.to} className="btn btn-sm btn-outline-primary" style={{ borderRadius: 999 }}>
            <i className={`bi ${a.icone} me-1`} aria-hidden="true"></i>{a.libelle}
          </Link>
        ))}
      </nav>
      <div
        role="tablist"
        aria-label={`Sous-vues du module ${moduleCourant.libelle}`}
        style={{
          display: 'flex', flexWrap: 'wrap', gap: 6, padding: '8px 12px',
          background: '#fff', borderBottom: '1px solid #e3edf7',
        }}
      >
        <span className="align-self-center small fw-bold text-uppercase text-muted me-2">
          <i className={`bi ${moduleCourant.icone} me-1`} aria-hidden="true"></i>
          {moduleCourant.libelle}
        </span>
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
      {sousVueActive.type === 'fenetre' && (
        <iframe
          key={srcFenetre(sousVueActive, utilisateur)}
          src={srcFenetre(sousVueActive, utilisateur)}
          title={`SYGET — ${moduleCourant.libelle} — ${sousVueActive.libelle}`}
          style={{ width: '100%', flex: 1, border: 'none', display: 'block', background: '#f4f7fa' }}
        />
      )}
      {sousVueActive.type === 'selecteur' && <SelecteurFenetre sousVue={sousVueActive} utilisateur={utilisateur} />}
      {sousVueActive.type === 'natif-registre' && (
        <div style={{ flex: 1, overflowY: 'auto', padding: '0 12px 12px' }}><PanneauRegistre /></div>
      )}
      {sousVueActive.type === 'natif-outbox' && (
        <div style={{ flex: 1, overflowY: 'auto', padding: '0 12px 12px' }}><PanneauOutbox /></div>
      )}
    </div>
  )
}

export { MODULES as MODULES_SYGET }
