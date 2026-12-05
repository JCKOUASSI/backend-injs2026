import { useEffect, useMemo, useState } from 'react'
import { Link, useLocation, useSearchParams } from 'react-router-dom'
import { useAuth } from '../../context/AuthContext'
import sygetApi from '../../services/syget'

/**
 * Hub SYGET — navigation portée par le hub, fenêtres SYGET sans nav bar.
 *
 * Exigence client : « la fenêtre de chaque menu du hub SYGET ne doit plus
 * afficher de nav bar ». Le chrome SYGET (barre latérale navy + barre de
 * titre) est donc reproduit NATIVEMENT ici (mêmes 7 modules exacts, même
 * langage visuel que les captures de production), et chaque fenêtre embarque
 * la page SYGET réelle SANS sa barre latérale ni sa barre de titre :
 *
 * - l'iframe passe par le proxy `/syget-app/` (SSO transparent `injs_user`) ;
 * - epdtinjs détecte le mode « fenêtre embarquée » via l'en-tête SSO du proxy
 *   (`X-INJS-LMD-USER`) et retire sidebar + topbar de `base.html` ;
 * - l'admin Django (Unfold, hors `base.html`) est masqué par le CSS injecté
 *   dans le proxy.
 *
 * Mode hybride (arbitrage client) : panneaux natifs INJS LMD sous la fenêtre
 * Administration (registre Interop + file Outbox Présences QR), seules données
 * dont INJS LMD est propriétaire ; sélecteurs natifs pour les pages SYGET
 * contextuelles (groupes d'une formation, planning d'un groupe).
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
    <div className="d-flex flex-column gap-2" style={{ flex: 1, minHeight: 0, padding: '10px 12px' }}>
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

  const changerSousVue = (id) => {
    const params = new URLSearchParams(searchParams)
    if (id !== moduleCourant.sousVues[0].id) params.set('sous', id)
    else params.delete('sous')
    params.delete('tab')
    setSearchParams(params, { replace: true })
  }

  const utilisateur = (user?.username || '').trim()
  const avecPanneaux = moduleCourant.id === 'administration'
  const src = srcFenetre(sousVueActive, utilisateur)

  return (
    <div style={{ display: 'flex', height: '100vh', background: '#f4f7fa', overflow: 'hidden' }}>
      {/* Barre latérale du hub — reproduction du chrome SYGET (captures) :
          mêmes 7 modules exacts + Livrables en pied, mêmes styles. */}
      <nav
        aria-label="Navigation SYGET"
        style={{
          width: 250,
          flex: '0 0 250px',
          background: 'linear-gradient(180deg, #0a2540 0%, #102d4d 100%)',
          padding: '18px 14px',
          display: 'flex',
          flexDirection: 'column',
          gap: 6,
          overflowY: 'auto',
        }}
      >
        <Link to="/syget" style={{ display: 'flex', alignItems: 'center', gap: 10, textDecoration: 'none', padding: '8px 10px' }}>
          <span
            style={{
              width: 34, height: 34, borderRadius: 11, display: 'grid', placeItems: 'center',
              background: '#0284c7', color: '#fff', fontSize: '1.1rem',
            }}
          >
            <i className="bi bi-award-fill" aria-hidden="true"></i>
          </span>
          <span style={{ display: 'flex', flexDirection: 'column', lineHeight: 1.05 }}>
            <span style={{ fontWeight: 800, letterSpacing: '.3px', fontSize: '.98rem', color: '#fff' }}>SYGET-INJS</span>
            <span style={{ fontSize: '.68rem', color: '#94a3b8', fontWeight: 600, marginTop: 2 }}>INJS Abidjan</span>
          </span>
        </Link>

        <div
          style={{
            fontSize: '.72rem', textTransform: 'uppercase', letterSpacing: '.7px',
            color: '#94a3b8', margin: '10px 10px 2px', fontWeight: 700,
          }}
        >
          Navigation
        </div>
        {MODULES.filter((m) => m.id !== 'livrables').map((m) => {
          const actif = m.id === moduleCourant.id
          return (
            <Link
              key={m.id}
              to={`/syget${m.id === 'accueil' ? '' : `/${m.id}`}`}
              aria-current={actif ? 'page' : undefined}
              style={{
                display: 'flex', alignItems: 'center', gap: 10, textDecoration: 'none',
                color: actif ? '#fff' : '#cbd5e1', padding: '10px 12px', borderRadius: 12,
                fontWeight: 600, background: actif ? '#0284c7' : 'transparent',
              }}
            >
              <i className={`bi ${m.icone}`} aria-hidden="true" style={{ width: 18, textAlign: 'center' }}></i>
              {m.libelle}
            </Link>
          )
        })}

        <div style={{ marginTop: 'auto', paddingTop: 12 }}>
          <Link
            to="/syget/livrables"
            aria-current={moduleCourant.id === 'livrables' ? 'page' : undefined}
            className="btn btn-sm w-100 rounded-pill mb-2"
            style={{
              fontWeight: 700,
              background: moduleCourant.id === 'livrables' ? '#0284c7' : 'rgba(255,255,255,.08)',
              color: '#fff',
              border: '1px solid rgba(255,255,255,.18)',
            }}
          >
            <i className="bi bi-cloud-arrow-down-fill me-1" aria-hidden="true"></i>
            Télécharger Livrables
          </Link>
          <div
            style={{
              padding: 12, borderRadius: 14, background: 'rgba(15,23,42,.6)',
              border: '1px solid rgba(255,255,255,.1)', color: '#cbd5e1',
            }}
          >
            <div className="small fw-semibold mb-2" style={{ color: '#fff' }}>
              <i className="bi bi-person-check me-1" aria-hidden="true"></i>
              Connecté : {utilisateur || '—'} · sans fenêtre de connexion
            </div>
            <Link to="/" className="btn btn-sm btn-outline-secondary w-100 rounded-pill" style={{ color: '#cbd5e1', borderColor: 'rgba(255,255,255,.35)' }}>
              <i className="bi bi-box-arrow-left me-1" aria-hidden="true"></i>
              Retour INJS LMD
            </Link>
          </div>
        </div>
      </nav>

      {/* Zone principale : barre de titre du hub + fenêtre SYGET sans nav bar */}
      <div style={{ flex: 1, minWidth: 0, display: 'flex', flexDirection: 'column', overflow: 'hidden' }}>
        <header
          style={{
            display: 'flex', alignItems: 'center', gap: 10, flexWrap: 'wrap',
            padding: '12px 20px', background: '#f8fafc', borderBottom: '1px solid #e2e8f0',
          }}
        >
          <div style={{ fontWeight: 700, color: '#0f172a' }}>
            <i className={`bi ${moduleCourant.icone} me-2`} aria-hidden="true"></i>
            {moduleCourant.libelle}
          </div>
          <span style={{ flex: 1 }} />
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
        </header>

        <div style={{ flex: 1, minHeight: 0, overflowY: 'auto', display: 'flex', flexDirection: 'column' }}>
          {sousVueActive.type === 'fenetre' && (
            <iframe
              key={src}
              src={src}
              title={`SYGET — ${moduleCourant.libelle} — ${sousVueActive.libelle}`}
              style={{
                width: '100%',
                height: avecPanneaux ? '62vh' : undefined,
                flex: avecPanneaux ? undefined : 1,
                minHeight: avecPanneaux ? undefined : 0,
                border: 'none',
                display: 'block',
                background: '#f4f7fa',
              }}
            />
          )}
          {sousVueActive.type === 'selecteur' && <SelecteurFenetre sousVue={sousVueActive} utilisateur={utilisateur} />}
          {avecPanneaux && (
            <div style={{ maxWidth: 1440, width: '100%', margin: '0 auto', padding: '0 14px 24px' }}>
              <h2 className="h6 fw-bold mt-3 mb-0" style={{ color: '#0a2540' }}>
                <i className="bi bi-plug-fill me-2" aria-hidden="true"></i>
                Interopérabilité INJS LMD ↔ SYGET (données propriétaires INJS LMD)
              </h2>
              <PanneauRegistre />
              <PanneauOutbox />
            </div>
          )}
        </div>
      </div>
    </div>
  )
}

export { MODULES as MODULES_SYGET }
