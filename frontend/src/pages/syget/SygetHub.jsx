import { useCallback, useEffect, useState } from 'react'
import sygetApi from '../../services/syget'

function extractList(res) {
  const d = res?.data
  if (Array.isArray(d)) return d
  if (Array.isArray(d?.results)) return d.results
  return []
}

export default function SygetHub() {
  const [tab, setTab] = useState('formations')
  const [loading, setLoading] = useState(true)
  const [busy, setBusy] = useState(false)
  const [message, setMessage] = useState(null)
  const [error, setError] = useState(null)

  const [formations, setFormations] = useState([])
  const [modules, setModules] = useState([])
  const [groupes, setGroupes] = useState([])
  const [seances, setSeances] = useState([])
  const [interopSeances, setInteropSeances] = useState([])
  const [outboxEvents, setOutboxEvents] = useState([])

  // Formulaire rapide création groupe
  const [newGroupe, setNewGroupe] = useState({ formation: '', nom: '', type_groupe: 'GROUPE' })
  // Formulaire rapide création séance
  const [newSeance, setNewSeance] = useState({
    groupe: '',
    module: '',
    date: new Date().toISOString().slice(0, 10),
    heure_debut: '08:00',
    heure_fin: '10:00',
    duree_minutes: 120,
    site_nom: 'INJS Marcory',
    batiment_nom: 'Bloc A',
    salle_nom: 'Salle 1',
    formateur_nom: '',
    formateur_prenom: '',
  })

  const loadAll = useCallback(async () => {
    setLoading(true)
    setError(null)
    try {
      const [fRes, mRes, gRes, sRes, iRes, oRes] = await Promise.all([
        sygetApi.getFormations(),
        sygetApi.getModules(),
        sygetApi.getGroupes(),
        sygetApi.getSeances(),
        sygetApi.getInteropSeances(),
        sygetApi.getOutboxEvents(false),
      ])
      setFormations(extractList(fRes))
      setModules(extractList(mRes))
      setGroupes(extractList(gRes))
      setSeances(extractList(sRes))
      setInteropSeances(iRes?.data?.seances || [])
      setOutboxEvents(oRes?.data?.evenements || [])
    } catch (err) {
      setError(err?.response?.data?.message || err?.message || 'Erreur de chargement SYGET.')
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    loadAll()
  }, [loadAll])

  const handleSync = async () => {
    setBusy(true)
    setMessage(null)
    setError(null)
    try {
      const res = await sygetApi.syncReferentiels()
      const sync = res?.data?.sync
      setMessage(
        `Synchronisation terminée — Formations : +${sync?.formations?.created || 0} / Modules : +${sync?.modules?.created || 0}`
      )
      await loadAll()
    } catch (err) {
      setError(err?.response?.data?.message || 'Échec de la synchronisation.')
    } finally {
      setBusy(false)
    }
  }

  const handleCreateGroupe = async (e) => {
    e.preventDefault()
    if (!newGroupe.formation || !newGroupe.nom.trim()) return
    setBusy(true)
    setError(null)
    try {
      await sygetApi.createGroupe({
        formation: Number(newGroupe.formation),
        nom: newGroupe.nom.trim(),
        type_groupe: newGroupe.type_groupe,
      })
      setNewGroupe({ formation: '', nom: '', type_groupe: 'GROUPE' })
      setMessage('Groupe SYGET créé.')
      await loadAll()
    } catch (err) {
      setError(err?.response?.data?.detail || 'Impossible de créer le groupe.')
    } finally {
      setBusy(false)
    }
  }

  const handleCreateSeance = async (e) => {
    e.preventDefault()
    if (!newSeance.groupe || !newSeance.module) return
    setBusy(true)
    setError(null)
    try {
      await sygetApi.createSeance({
        ...newSeance,
        groupe: Number(newSeance.groupe),
        module: Number(newSeance.module),
        duree_minutes: Number(newSeance.duree_minutes) || 120,
      })
      setMessage('Séance SYGET créée.')
      await loadAll()
    } catch (err) {
      setError(err?.response?.data?.detail || 'Impossible de créer la séance.')
    } finally {
      setBusy(false)
    }
  }

  const handlePublierSeance = async (id) => {
    setBusy(true)
    setError(null)
    try {
      const res = await sygetApi.publierSeance(id)
      setMessage(`Séance publiée (v${res?.data?.version}) — UUID ${res?.data?.seance_uuid}`)
      await loadAll()
    } catch (err) {
      setError(err?.response?.data?.message || 'Impossible de publier la séance.')
    } finally {
      setBusy(false)
    }
  }

  const handleDepublier = async (uuid) => {
    setBusy(true)
    setError(null)
    try {
      await sygetApi.depublierSeance(uuid, 'Dépublication depuis SYGET INJS LMD')
      setMessage(`Séance ${uuid} dépubliée.`)
      await loadAll()
    } catch (err) {
      setError(err?.response?.data?.message || 'Impossible de dépublier la séance.')
    } finally {
      setBusy(false)
    }
  }

  const handleAcquitter = async (eventUuid) => {
    setBusy(true)
    setError(null)
    try {
      await sygetApi.acquitterEvent(eventUuid)
      setMessage(`Événement ${eventUuid} acquitté.`)
      await loadAll()
    } catch (err) {
      setError(err?.response?.data?.message || 'Échec acquittement.')
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="container-fluid py-3">
      <div className="d-flex flex-wrap justify-content-between align-items-center gap-2 mb-3">
        <div>
          <h2 className="mb-0">SYGET — Emplois du temps INJS LMD</h2>
          <small className="text-muted">
            Module intégré SYGET (remplacement additif de GET INJS, publication canonique vers Présences QR)
          </small>
        </div>
        <div className="d-flex gap-2">
          <button
            type="button"
            className="btn btn-outline-primary btn-sm"
            onClick={handleSync}
            disabled={busy}
          >
            <i className="bi bi-arrow-repeat me-1" />
            Synchroniser référentiels INJS LMD
          </button>
          <button
            type="button"
            className="btn btn-outline-secondary btn-sm"
            onClick={loadAll}
            disabled={loading || busy}
          >
            Actualiser
          </button>
        </div>
      </div>

      {message && (
        <div className="alert alert-success py-2 d-flex justify-content-between align-items-center">
          <span>{message}</span>
          <button type="button" className="btn-close btn-sm" onClick={() => setMessage(null)} />
        </div>
      )}
      {error && (
        <div className="alert alert-danger py-2 d-flex justify-content-between align-items-center">
          <span>{error}</span>
          <button type="button" className="btn-close btn-sm" onClick={() => setError(null)} />
        </div>
      )}

      {/* KPIs */}
      <div className="row g-3 mb-3">
        {[
          { label: 'Formations SYGET', value: formations.length },
          { label: 'Modules officiels', value: modules.length },
          { label: 'Groupes', value: groupes.length },
          { label: 'Séances planifiées', value: seances.length },
          { label: 'Publiées (Interop)', value: interopSeances.length },
          { label: 'Événements Outbox', value: outboxEvents.length },
        ].map((kpi) => (
          <div className="col-6 col-md-4 col-lg-2" key={kpi.label}>
            <div className="card h-100">
              <div className="card-body py-2 px-3">
                <div className="text-muted small">{kpi.label}</div>
                <div className="fs-4 fw-bold">{kpi.value}</div>
              </div>
            </div>
          </div>
        ))}
      </div>

      {/* Onglets */}
      <ul className="nav nav-tabs mb-3">
        <li className="nav-item">
          <button
            type="button"
            className={`nav-link ${tab === 'formations' ? 'active' : ''}`}
            onClick={() => setTab('formations')}
          >
            Formations & Groupes ({formations.length})
          </button>
        </li>
        <li className="nav-item">
          <button
            type="button"
            className={`nav-link ${tab === 'seances' ? 'active' : ''}`}
            onClick={() => setTab('seances')}
          >
            Séances & Publication ({seances.length})
          </button>
        </li>
        <li className="nav-item">
          <button
            type="button"
            className={`nav-link ${tab === 'interop' ? 'active' : ''}`}
            onClick={() => setTab('interop')}
          >
            Interop & Outbox Présences QR ({outboxEvents.length})
          </button>
        </li>
      </ul>

      {loading ? (
        <div className="text-muted py-4">Chargement des données SYGET…</div>
      ) : tab === 'formations' ? (
        <div className="row g-3">
          <div className="col-lg-7">
            <div className="card">
              <div className="card-header fw-semibold">Formations SYGET synchronisées</div>
              <div className="table-responsive">
                <table className="table table-sm table-hover mb-0">
                  <thead>
                    <tr>
                      <th>Intitulé</th>
                      <th>Type</th>
                      <th>Filière / Vague</th>
                    </tr>
                  </thead>
                  <tbody>
                    {formations.map((f) => (
                      <tr key={f.id}>
                        <td>{f.intitule}</td>
                        <td><span className="badge text-bg-light">{f.type_formation_code}</span></td>
                        <td>{f.vague || '—'}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          </div>
          <div className="col-lg-5">
            <div className="card mb-3">
              <div className="card-header fw-semibold">Nouveau groupe SYGET</div>
              <form className="card-body d-flex flex-column gap-2" onSubmit={handleCreateGroupe}>
                <select
                  className="form-select form-select-sm"
                  value={newGroupe.formation}
                  onChange={(e) => setNewGroupe({ ...newGroupe, formation: e.target.value })}
                  required
                >
                  <option value="">— Choisir une formation —</option>
                  {formations.map((f) => (
                    <option key={f.id} value={f.id}>{f.intitule}</option>
                  ))}
                </select>
                <input
                  type="text"
                  className="form-control form-control-sm"
                  placeholder="Nom du groupe (ex: G1-L1)"
                  value={newGroupe.nom}
                  onChange={(e) => setNewGroupe({ ...newGroupe, nom: e.target.value })}
                  required
                />
                <button type="submit" className="btn btn-primary btn-sm" disabled={busy}>
                  Créer le groupe
                </button>
              </form>
            </div>
            <div className="card">
              <div className="card-header fw-semibold">Groupes existants ({groupes.length})</div>
              <ul className="list-group list-group-flush">
                {groupes.length === 0 ? (
                  <li className="list-group-item text-muted small">Aucun groupe créé.</li>
                ) : (
                  groupes.map((g) => (
                    <li key={g.id} className="list-group-item d-flex justify-content-between align-items-center py-2">
                      <span>
                        <strong>{g.nom}</strong> <small className="text-muted">({g.formation_intitule})</small>
                      </span>
                      <span className="badge text-bg-secondary">{g.type_groupe}</span>
                    </li>
                  ))
                )}
              </ul>
            </div>
          </div>
        </div>
      ) : tab === 'seances' ? (
        <div className="row g-3">
          <div className="col-lg-4">
            <div className="card">
              <div className="card-header fw-semibold">Planifier une séance SYGET</div>
              <form className="card-body d-flex flex-column gap-2" onSubmit={handleCreateSeance}>
                <select
                  className="form-select form-select-sm"
                  value={newSeance.groupe}
                  onChange={(e) => setNewSeance({ ...newSeance, groupe: e.target.value })}
                  required
                >
                  <option value="">— Groupe —</option>
                  {groupes.map((g) => (
                    <option key={g.id} value={g.id}>{g.nom} ({g.formation_intitule})</option>
                  ))}
                </select>
                <select
                  className="form-select form-select-sm"
                  value={newSeance.module}
                  onChange={(e) => setNewSeance({ ...newSeance, module: e.target.value })}
                  required
                >
                  <option value="">— Module —</option>
                  {modules.map((m) => (
                    <option key={m.id} value={m.id}>{m.titre}</option>
                  ))}
                </select>
                <div className="row g-2">
                  <div className="col-12">
                    <input
                      type="date"
                      className="form-control form-control-sm"
                      value={newSeance.date}
                      onChange={(e) => setNewSeance({ ...newSeance, date: e.target.value })}
                      required
                    />
                  </div>
                  <div className="col-6">
                    <input
                      type="time"
                      className="form-control form-control-sm"
                      value={newSeance.heure_debut}
                      onChange={(e) => setNewSeance({ ...newSeance, heure_debut: e.target.value })}
                      required
                    />
                  </div>
                  <div className="col-6">
                    <input
                      type="time"
                      className="form-control form-control-sm"
                      value={newSeance.heure_fin}
                      onChange={(e) => setNewSeance({ ...newSeance, heure_fin: e.target.value })}
                      required
                    />
                  </div>
                </div>
                <input
                  type="text"
                  className="form-control form-control-sm"
                  placeholder="Salle"
                  value={newSeance.salle_nom}
                  onChange={(e) => setNewSeance({ ...newSeance, salle_nom: e.target.value })}
                />
                <input
                  type="text"
                  className="form-control form-control-sm"
                  placeholder="Nom du formateur"
                  value={newSeance.formateur_nom}
                  onChange={(e) => setNewSeance({ ...newSeance, formateur_nom: e.target.value })}
                />
                <button type="submit" className="btn btn-primary btn-sm" disabled={busy}>
                  Enregistrer la séance
                </button>
              </form>
            </div>
          </div>
          <div className="col-lg-8">
            <div className="card">
              <div className="card-header fw-semibold">Séances planifiées ({seances.length})</div>
              <div className="table-responsive">
                <table className="table table-sm table-hover mb-0">
                  <thead>
                    <tr>
                      <th>Date</th>
                      <th>Horaire</th>
                      <th>Groupe</th>
                      <th>Module</th>
                      <th>Salle</th>
                      <th />
                    </tr>
                  </thead>
                  <tbody>
                    {seances.length === 0 ? (
                      <tr>
                        <td colSpan={6} className="text-muted text-center py-3">
                          Aucune séance planifiée.
                        </td>
                      </tr>
                    ) : (
                      seances.map((s) => (
                        <tr key={s.id}>
                          <td>{s.date}</td>
                          <td>{s.heure_debut?.slice(0, 5)} – {s.heure_fin?.slice(0, 5)}</td>
                          <td>{s.groupe_nom}</td>
                          <td>{s.module_titre}</td>
                          <td>{s.salle_nom || '—'}</td>
                          <td className="text-end">
                            <button
                              type="button"
                              className="btn btn-success btn-sm"
                              onClick={() => handlePublierSeance(s.id)}
                              disabled={busy}
                            >
                              Publier
                            </button>
                          </td>
                        </tr>
                      ))
                    )}
                  </tbody>
                </table>
              </div>
            </div>
          </div>
        </div>
      ) : (
        <div className="row g-3">
          <div className="col-lg-6">
            <div className="card">
              <div className="card-header fw-semibold">Séances publiées (Registre Interop)</div>
              <div className="table-responsive">
                <table className="table table-sm mb-0">
                  <thead>
                    <tr>
                      <th>UUID</th>
                      <th>Version</th>
                      <th>Statut</th>
                      <th>Pointage</th>
                      <th />
                    </tr>
                  </thead>
                  <tbody>
                    {interopSeances.length === 0 ? (
                      <tr>
                        <td colSpan={5} className="text-muted text-center py-3">Aucune séance publiée.</td>
                      </tr>
                    ) : (
                      interopSeances.map((s) => (
                        <tr key={s.seance_uuid}>
                          <td><code className="small">{s.seance_uuid.slice(0, 8)}…</code></td>
                          <td>v{s.version}</td>
                          <td><span className="badge text-bg-info">{s.statut}</span></td>
                          <td>{s.etat_pointage}</td>
                          <td className="text-end">
                            <button
                              type="button"
                              className="btn btn-outline-danger btn-sm"
                              onClick={() => handleDepublier(s.seance_uuid)}
                              disabled={busy}
                            >
                              Dépublier
                            </button>
                          </td>
                        </tr>
                      ))
                    )}
                  </tbody>
                </table>
              </div>
            </div>
          </div>
          <div className="col-lg-6">
            <div className="card">
              <div className="card-header fw-semibold">Outbox Événements</div>
              <div className="table-responsive">
                <table className="table table-sm mb-0">
                  <thead>
                    <tr>
                      <th>Type</th>
                      <th>Version</th>
                      <th>Statut</th>
                      <th>Pull</th>
                      <th />
                    </tr>
                  </thead>
                  <tbody>
                    {outboxEvents.length === 0 ? (
                      <tr>
                        <td colSpan={5} className="text-muted text-center py-3">Aucun événement outbox.</td>
                      </tr>
                    ) : (
                      outboxEvents.map((ev) => (
                        <tr key={ev.event_uuid}>
                          <td><code className="small">{ev.event_type}</code></td>
                          <td>v{ev.seance_version}</td>
                          <td>{ev.statut_livraison}</td>
                          <td>{ev.consomme_par_pull ? 'Acquitté' : 'En attente'}</td>
                          <td className="text-end">
                            {!ev.consomme_par_pull && (
                              <button
                                type="button"
                                className="btn btn-outline-secondary btn-sm"
                                onClick={() => handleAcquitter(ev.event_uuid)}
                                disabled={busy}
                              >
                                Acquitter
                              </button>
                            )}
                          </td>
                        </tr>
                      ))
                    )}
                  </tbody>
                </table>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
