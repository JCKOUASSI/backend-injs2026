import { useEffect, useState } from 'react'
import { Link, useLocation } from 'react-router-dom'
import { useAuth } from '../../context/AuthContext'
import sygetApi from '../../services/syget'

/**
 * Hub SYGET plein cadre — chaque page du hub EST la page SYGET de production.
 *
 * Arbitrage visuel (captures syget-injs.abidjan.ci fournies par le client) :
 * chaque menu du hub doit afficher exactement la page SYGET équivalente,
 * barre latérale sombre et barre de titre comprises. Le hub n'ajoute donc
 * AUCUN chrome propre : il monte la fenêtre réelle (proxy `/syget-app/`,
 * SSO transparent `injs_user`) en plein cadre, et la navigation entre les
 * 7 modules est portée par la barre latérale SYGET elle-même, dans la fenêtre.
 *
 * Seule extension, sous la page Administration (données propriétaires
 * INJS LMD, sans équivalent SYGET) : les panneaux natifs Registre Interop
 * et File Outbox, empilés sous la fenêtre, dans le même langage visuel.
 */
const MODULES = [
  { id: 'accueil', libelle: 'Accueil', chemin: '/syget-app/accueil/' },
  { id: 'formations', libelle: 'Formations', chemin: '/syget-app/formations/' },
  { id: 'auditeurs', libelle: 'Auditeurs', chemin: '/syget-app/auditeurs/' },
  { id: 'formateurs', libelle: 'Formateurs', chemin: '/syget-app/formations/formateurs/' },
  { id: 'parametrage', libelle: 'Paramétrage', chemin: '/syget-app/parametrage/' },
  { id: 'simulation', libelle: 'Simulation', chemin: '/syget-app/simulation/' },
  { id: 'administration', libelle: 'Administration', chemin: '/syget-app/admin/' },
  // Page SYGET réelle, hors barre latérale (captures) : atteignable par URL
  // hub et depuis les panneaux natifs de l'Administration.
  { id: 'livrables', libelle: 'Télécharger Livrables', chemin: '/syget-app/livrables/' },
]

/** Chemins historiques renommés : /syget/etudiants → Auditeurs, etc. */
const ALIAS = { etudiants: 'auditeurs', enseignants: 'formateurs' }

/** normalise une réponse paginée ou liste brute */
const commeListe = (x) => (Array.isArray(x) ? x : x?.results ?? x?.data?.results ?? x?.data ?? [])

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

export default function SygetHub({ ongletInitial = 'accueil' }) {
  const location = useLocation()
  const { user } = useAuth()

  const brut = location.pathname.replace(/^\/syget\/?/, '').split('/')[0]
  const moduleActif = ALIAS[brut] ?? brut
  const moduleCourant =
    MODULES.find((m) => m.id === moduleActif) ??
    MODULES.find((m) => m.id === (ALIAS[ongletInitial] ?? ongletInitial)) ??
    MODULES[0]

  const utilisateur = (user?.username || '').trim()
  const src = `${moduleCourant.chemin}${utilisateur ? `?injs_user=${encodeURIComponent(utilisateur)}` : ''}`
  const avecPanneaux = moduleCourant.id === 'administration'

  return (
    <div style={{ background: '#f4f7fa', minHeight: '100vh' }}>
      <iframe
        key={src}
        src={src}
        title={`SYGET-INJS — ${moduleCourant.libelle}`}
        style={{
          width: '100%',
          height: avecPanneaux ? '74vh' : '100vh',
          border: 'none',
          display: 'block',
          background: '#f4f7fa',
        }}
      />
      {avecPanneaux && (
        <div style={{ maxWidth: 1440, margin: '0 auto', padding: '0 14px 24px' }}>
          <div className="d-flex flex-wrap align-items-center gap-2 mt-3">
            <h2 className="h5 fw-bold mb-0 me-auto" style={{ color: '#0a2540' }}>
              <i className="bi bi-plug-fill me-2" aria-hidden="true"></i>
              Interopérabilité INJS LMD ↔ SYGET (données propriétaires INJS LMD)
            </h2>
            <Link to="/syget/livrables" className="btn btn-sm btn-success rounded-pill">
              <i className="bi bi-cloud-arrow-down-fill me-1" aria-hidden="true"></i>
              Télécharger Livrables
            </Link>
            <Link to="/" className="btn btn-sm btn-outline-primary rounded-pill">
              <i className="bi bi-box-arrow-left me-1" aria-hidden="true"></i>
              Retour INJS LMD
            </Link>
          </div>
          <PanneauRegistre />
          <PanneauOutbox />
        </div>
      )}
    </div>
  )
}

export { MODULES as MODULES_SYGET }
