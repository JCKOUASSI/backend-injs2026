import { useCallback, useEffect, useState } from 'react'
import { useSearchParams } from 'react-router-dom'
import sygetApi from '../../services/syget'

function extractList(res) {
  const d = res?.data
  if (Array.isArray(d)) return d
  if (Array.isArray(d?.results)) return d.results
  return []
}

const TABS = [
  { id: 'formations', label: 'Formations & Modules' },
  { id: 'groupes', label: 'Groupes' },
  { id: 'seances', label: 'Séances & Publication' },
  { id: 'simulation', label: 'Simulation & Génération' },
  { id: 'interop', label: 'Interop & Présences QR' },
]

const s = {
  page: { padding: '20px 24px', maxWidth: 1400, margin: '0 auto' },
  header: {
    display: 'flex',
    flexWrap: 'wrap',
    justifyContent: 'space-between',
    alignItems: 'center',
    gap: 12,
    marginBottom: 20,
  },
  title: { margin: 0, fontSize: 22, fontWeight: 700, color: '#0f172a' },
  subtitle: { margin: '4px 0 0', fontSize: 13, color: '#64748b' },
  btnRow: { display: 'flex', gap: 8, flexWrap: 'wrap' },
  btnPrimary: {
    background: '#1d4ed8',
    color: '#fff',
    border: 'none',
    borderRadius: 8,
    padding: '8px 14px',
    fontSize: 13,
    fontWeight: 600,
    cursor: 'pointer',
  },
  btnSecondary: {
    background: '#fff',
    color: '#1e293b',
    border: '1px solid #cbd5e1',
    borderRadius: 8,
    padding: '8px 14px',
    fontSize: 13,
    fontWeight: 500,
    cursor: 'pointer',
  },
  btnSuccess: {
    background: '#059669',
    color: '#fff',
    border: 'none',
    borderRadius: 6,
    padding: '5px 10px',
    fontSize: 12,
    fontWeight: 600,
    cursor: 'pointer',
  },
  btnDanger: {
    background: '#fff',
    color: '#dc2626',
    border: '1px solid #fca5a5',
    borderRadius: 6,
    padding: '5px 10px',
    fontSize: 12,
    fontWeight: 600,
    cursor: 'pointer',
  },
  kpiGrid: {
    display: 'grid',
    gridTemplateColumns: 'repeat(auto-fit, minmax(175px, 1fr))',
    gap: 12,
    marginBottom: 20,
  },
  kpiCard: {
    background: '#fff',
    border: '1px solid #e2e8f0',
    borderRadius: 12,
    padding: '14px 16px',
    boxShadow: '0 1px 2px rgba(15,23,42,0.04)',
  },
  kpiLabel: { fontSize: 12, color: '#64748b', marginBottom: 4 },
  kpiValue: { fontSize: 24, fontWeight: 700, color: '#0f172a' },
  tabBar: {
    display: 'flex',
    flexWrap: 'wrap',
    gap: 6,
    borderBottom: '1px solid #e2e8f0',
    paddingBottom: 10,
    marginBottom: 20,
  },
  tab: (active) => ({
    padding: '8px 14px',
    borderRadius: 8,
    border: active ? '1px solid #1d4ed8' : '1px solid #e2e8f0',
    background: active ? '#1d4ed8' : '#fff',
    color: active ? '#fff' : '#334155',
    fontSize: 13,
    fontWeight: 600,
    cursor: 'pointer',
  }),
  card: {
    background: '#fff',
    border: '1px solid #e2e8f0',
    borderRadius: 12,
    overflow: 'hidden',
    boxShadow: '0 1px 2px rgba(15,23,42,0.04)',
  },
  cardHeader: {
    padding: '12px 16px',
    borderBottom: '1px solid #e2e8f0',
    fontWeight: 700,
    fontSize: 14,
    color: '#0f172a',
    background: '#f8fafc',
  },
  cardBody: { padding: 16 },
  input: {
    width: '100%',
    padding: '8px 10px',
    borderRadius: 8,
    border: '1px solid #cbd5e1',
    fontSize: 13,
    boxSizing: 'border-box',
  },
  table: { width: '100%', borderCollapse: 'collapse', fontSize: 13 },
  th: {
    textAlign: 'left',
    padding: '10px 12px',
    borderBottom: '1px solid #e2e8f0',
    color: '#475569',
    fontWeight: 600,
    background: '#f8fafc',
  },
  td: { padding: '10px 12px', borderBottom: '1px solid #f1f5f9', color: '#0f172a' },
  badge: {
    display: 'inline-block',
    padding: '2px 8px',
    borderRadius: 999,
    fontSize: 11,
    fontWeight: 600,
    background: '#eff6ff',
    color: '#1d4ed8',
  },
  alertSuccess: {
    background: '#ecfdf5',
    border: '1px solid #6ee7b7',
    color: '#065f46',
    borderRadius: 8,
    padding: '10px 14px',
    marginBottom: 14,
    fontSize: 13,
    display: 'flex',
    justifyContent: 'space-between',
  },
  alertError: {
    background: '#fef2f2',
    border: '1px solid #fca5a5',
    color: '#991b1b',
    borderRadius: 8,
    padding: '10px 14px',
    marginBottom: 14,
    fontSize: 13,
    display: 'flex',
    justifyContent: 'space-between',
  },
  twoCol: {
    display: 'grid',
    gridTemplateColumns: 'repeat(auto-fit, minmax(360px, 1fr))',
    gap: 16,
  },
}

export default function SygetHub() {
  const [searchParams, setSearchParams] = useSearchParams()
  const activeTab = TABS.some((t) => t.id === searchParams.get('tab'))
    ? searchParams.get('tab')
    : 'formations'

  const setTab = (nextTab) => setSearchParams({ tab: nextTab })

  const [loading, setLoading] = useState(true)
  const [busy, setBusy] = useState(false)
  const [message, setMessage] = useState(null)
  const [error, setError] = useState(null)

  const [formations, setFormations] = useState([])
  const [modules, setModules] = useState([])
  const [groupes, setGroupes] = useState([])
  const [seances, setSeances] = useState([])
  const [conflits, setConflits] = useState([])
  const [interopSeances, setInteropSeances] = useState([])
  const [outboxEvents, setOutboxEvents] = useState([])
  const [simResult, setSimResult] = useState(null)

  const [newGroupe, setNewGroupe] = useState({ formation: '', nom: '', type_groupe: 'GROUPE' })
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
  const [genForm, setGenForm] = useState({
    groupe: '',
    module: '',
    date_debut: new Date().toISOString().slice(0, 10),
    heure_debut: '08:00',
    heure_fin: '10:00',
    nb_seances: 5,
    salle_nom: 'Amphi 1',
    formateur_nom: '',
  })

  const loadAll = useCallback(async () => {
    setLoading(true)
    setError(null)
    try {
      const [fRes, mRes, gRes, sRes, cRes, iRes, oRes] = await Promise.all([
        sygetApi.getFormations(),
        sygetApi.getModules(),
        sygetApi.getGroupes(),
        sygetApi.getSeances(),
        sygetApi.getConflits(),
        sygetApi.getInteropSeances(),
        sygetApi.getOutboxEvents(false),
      ])
      setFormations(extractList(fRes))
      setModules(extractList(mRes))
      setGroupes(extractList(gRes))
      setSeances(extractList(sRes))
      setConflits(cRes?.data?.conflits || [])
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

  const handleGenerer = async (dryRun) => {
    if (!genForm.groupe || !genForm.module) {
      setError('Veuillez choisir un groupe et un module.')
      return
    }
    setBusy(true)
    setError(null)
    try {
      const res = await sygetApi.genererPlanningGroupe(genForm.groupe, {
        module: Number(genForm.module),
        date_debut: genForm.date_debut,
        heure_debut: genForm.heure_debut,
        heure_fin: genForm.heure_fin,
        nb_seances: Number(genForm.nb_seances) || 5,
        salle_nom: genForm.salle_nom,
        formateur_nom: genForm.formateur_nom,
        dry_run: dryRun,
      })
      setSimResult(res?.data)
      setMessage(
        dryRun
          ? `Simulation terminée : ${res?.data?.nb_planifiees} séances proposées (${res?.data?.nb_conflits_evites} conflits évités).`
          : `Génération réussie : ${res?.data?.nb_planifiees} séances créées (${res?.data?.nb_conflits_evites} conflits évités).`
      )
      if (!dryRun) await loadAll()
    } catch (err) {
      setError(err?.response?.data?.message || 'Erreur lors de la génération.')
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
    <div style={s.page}>
      <div style={s.header}>
        <div>
          <h1 style={s.title}>SYGET — Emplois du temps INJS LMD</h1>
          <p style={s.subtitle}>
            Système unique de gestion des emplois du temps (publication canonique vers Présences QR)
          </p>
        </div>
        <div style={s.btnRow}>
          <button type="button" style={s.btnPrimary} onClick={handleSync} disabled={busy}>
            <i className="bi bi-arrow-repeat" style={{ marginRight: 6 }} />
            Synchroniser référentiels INJS LMD
          </button>
          <button type="button" style={s.btnSecondary} onClick={loadAll} disabled={loading || busy}>
            Actualiser
          </button>
        </div>
      </div>

      {message && (
        <div style={s.alertSuccess}>
          <span>{message}</span>
          <button type="button" style={{ background: 'none', border: 'none', cursor: 'pointer' }} onClick={() => setMessage(null)}>✕</button>
        </div>
      )}
      {error && (
        <div style={s.alertError}>
          <span>{error}</span>
          <button type="button" style={{ background: 'none', border: 'none', cursor: 'pointer' }} onClick={() => setError(null)}>✕</button>
        </div>
      )}

      <div style={s.kpiGrid}>
        {[
          { label: 'Formations SYGET', value: formations.length },
          { label: 'Modules officiels', value: modules.length },
          { label: 'Groupes', value: groupes.length },
          { label: 'Séances planifiées', value: seances.length },
          { label: 'Conflits détectés', value: conflits.length },
          { label: 'Publiées (Interop)', value: interopSeances.length },
        ].map((kpi) => (
          <div style={s.kpiCard} key={kpi.label}>
            <div style={s.kpiLabel}>{kpi.label}</div>
            <div style={s.kpiValue}>{kpi.value}</div>
          </div>
        ))}
      </div>

      <div style={s.tabBar}>
        {TABS.map((t) => (
          <button key={t.id} type="button" style={s.tab(activeTab === t.id)} onClick={() => setTab(t.id)}>
            {t.label}
          </button>
        ))}
      </div>

      {loading ? (
        <div style={{ color: '#64748b', padding: 24 }}>Chargement des données SYGET…</div>
      ) : activeTab === 'formations' ? (
        <div style={s.card}>
          <div style={s.cardHeader}>Formations SYGET synchronisées ({formations.length})</div>
          <div style={{ overflowX: 'auto' }}>
            <table style={s.table}>
              <thead>
                <tr>
                  <th style={s.th}>Intitulé</th>
                  <th style={s.th}>Type</th>
                  <th style={s.th}>Filière / Vague</th>
                </tr>
              </thead>
              <tbody>
                {formations.map((f) => (
                  <tr key={f.id}>
                    <td style={s.td}>{f.intitule}</td>
                    <td style={s.td}><span style={s.badge}>{f.type_formation_code}</span></td>
                    <td style={s.td}>{f.vague || '—'}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      ) : activeTab === 'groupes' ? (
        <div style={s.twoCol}>
          <div style={s.card}>
            <div style={s.cardHeader}>Nouveau groupe SYGET</div>
            <form style={{ ...s.cardBody, display: 'flex', flexDirection: 'column', gap: 10 }} onSubmit={handleCreateGroupe}>
              <select
                style={s.input}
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
                style={s.input}
                placeholder="Nom du groupe (ex: G1-L1)"
                value={newGroupe.nom}
                onChange={(e) => setNewGroupe({ ...newGroupe, nom: e.target.value })}
                required
              />
              <button type="submit" style={s.btnPrimary} disabled={busy}>Créer le groupe</button>
            </form>
          </div>
          <div style={s.card}>
            <div style={s.cardHeader}>Groupes existants ({groupes.length})</div>
            <div style={s.cardBody}>
              {groupes.length === 0 ? (
                <div style={{ color: '#64748b', fontSize: 13 }}>Aucun groupe créé.</div>
              ) : (
                <table style={s.table}>
                  <thead>
                    <tr>
                      <th style={s.th}>Groupe</th>
                      <th style={s.th}>Formation</th>
                      <th style={s.th}>Type</th>
                    </tr>
                  </thead>
                  <tbody>
                    {groupes.map((g) => (
                      <tr key={g.id}>
                        <td style={s.td}><strong>{g.nom}</strong></td>
                        <td style={s.td}>{g.formation_intitule}</td>
                        <td style={s.td}><span style={s.badge}>{g.type_groupe}</span></td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              )}
            </div>
          </div>
        </div>
      ) : activeTab === 'seances' ? (
        <div style={s.twoCol}>
          <div style={s.card}>
            <div style={s.cardHeader}>Planifier une séance SYGET</div>
            <form style={{ ...s.cardBody, display: 'flex', flexDirection: 'column', gap: 10 }} onSubmit={handleCreateSeance}>
              <select style={s.input} value={newSeance.groupe} onChange={(e) => setNewSeance({ ...newSeance, groupe: e.target.value })} required>
                <option value="">— Groupe —</option>
                {groupes.map((g) => <option key={g.id} value={g.id}>{g.nom} ({g.formation_intitule})</option>)}
              </select>
              <select style={s.input} value={newSeance.module} onChange={(e) => setNewSeance({ ...newSeance, module: e.target.value })} required>
                <option value="">— Module —</option>
                {modules.map((m) => <option key={m.id} value={m.id}>{m.titre}</option>)}
              </select>
              <input type="date" style={s.input} value={newSeance.date} onChange={(e) => setNewSeance({ ...newSeance, date: e.target.value })} required />
              <div style={{ display: 'flex', gap: 8 }}>
                <input type="time" style={s.input} value={newSeance.heure_debut} onChange={(e) => setNewSeance({ ...newSeance, heure_debut: e.target.value })} required />
                <input type="time" style={s.input} value={newSeance.heure_fin} onChange={(e) => setNewSeance({ ...newSeance, heure_fin: e.target.value })} required />
              </div>
              <input type="text" style={s.input} placeholder="Salle" value={newSeance.salle_nom} onChange={(e) => setNewSeance({ ...newSeance, salle_nom: e.target.value })} />
              <input type="text" style={s.input} placeholder="Nom du formateur" value={newSeance.formateur_nom} onChange={(e) => setNewSeance({ ...newSeance, formateur_nom: e.target.value })} />
              <button type="submit" style={s.btnPrimary} disabled={busy}>Enregistrer la séance</button>
            </form>
          </div>
          <div style={s.card}>
            <div style={s.cardHeader}>Séances planifiées ({seances.length})</div>
            <div style={{ overflowX: 'auto' }}>
              <table style={s.table}>
                <thead>
                  <tr>
                    <th style={s.th}>Date</th>
                    <th style={s.th}>Horaire</th>
                    <th style={s.th}>Groupe</th>
                    <th style={s.th}>Module</th>
                    <th style={s.th}>Action</th>
                  </tr>
                </thead>
                <tbody>
                  {seances.length === 0 ? (
                    <tr><td colSpan={5} style={{ ...s.td, textAlign: 'center', color: '#64748b' }}>Aucune séance planifiée.</td></tr>
                  ) : (
                    seances.map((se) => (
                      <tr key={se.id}>
                        <td style={s.td}>{se.date}</td>
                        <td style={s.td}>{se.heure_debut?.slice(0, 5)}–{se.heure_fin?.slice(0, 5)}</td>
                        <td style={s.td}>{se.groupe_nom}</td>
                        <td style={s.td}>{se.module_titre}</td>
                        <td style={s.td}>
                          <button type="button" style={s.btnSuccess} onClick={() => handlePublierSeance(se.id)} disabled={busy}>Publier</button>
                        </td>
                      </tr>
                    ))
                  )}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      ) : activeTab === 'simulation' ? (
        <div style={s.twoCol}>
          <div style={s.card}>
            <div style={s.cardHeader}>Génération automatique sans conflit</div>
            <div style={{ ...s.cardBody, display: 'flex', flexDirection: 'column', gap: 10 }}>
              <select style={s.input} value={genForm.groupe} onChange={(e) => setGenForm({ ...genForm, groupe: e.target.value })}>
                <option value="">— Groupe —</option>
                {groupes.map((g) => <option key={g.id} value={g.id}>{g.nom} ({g.formation_intitule})</option>)}
              </select>
              <select style={s.input} value={genForm.module} onChange={(e) => setGenForm({ ...genForm, module: e.target.value })}>
                <option value="">— Module —</option>
                {modules.map((m) => <option key={m.id} value={m.id}>{m.titre}</option>)}
              </select>
              <input type="date" style={s.input} value={genForm.date_debut} onChange={(e) => setGenForm({ ...genForm, date_debut: e.target.value })} />
              <div style={{ display: 'flex', gap: 8 }}>
                <input type="time" style={s.input} value={genForm.heure_debut} onChange={(e) => setGenForm({ ...genForm, heure_debut: e.target.value })} />
                <input type="time" style={s.input} value={genForm.heure_fin} onChange={(e) => setGenForm({ ...genForm, heure_fin: e.target.value })} />
              </div>
              <input type="number" min={1} max={60} style={s.input} value={genForm.nb_seances} onChange={(e) => setGenForm({ ...genForm, nb_seances: e.target.value })} placeholder="Nombre de séances" />
              <input type="text" style={s.input} value={genForm.salle_nom} onChange={(e) => setGenForm({ ...genForm, salle_nom: e.target.value })} placeholder="Salle" />
              <div style={s.btnRow}>
                <button type="button" style={s.btnSecondary} onClick={() => handleGenerer(true)} disabled={busy}>Simuler (dry-run)</button>
                <button type="button" style={s.btnPrimary} onClick={() => handleGenerer(false)} disabled={busy}>Générer en base</button>
              </div>
            </div>
          </div>
          <div style={s.card}>
            <div style={s.cardHeader}>Résultat simulation & Audit conflits ({conflits.length})</div>
            <div style={s.cardBody}>
              {simResult ? (
                <div style={{ marginBottom: 14 }}>
                  <div style={{ fontWeight: 600, marginBottom: 6 }}>
                    {simResult.dry_run ? 'Simulation' : 'Génération'} : {simResult.nb_planifiees} séances ({simResult.nb_conflits_evites} conflits évités)
                  </div>
                  <ul style={{ margin: 0, paddingLeft: 18, fontSize: 13 }}>
                    {(simResult.seances || []).map((se, i) => (
                      <li key={i}>{se.date} — {se.heure_debut} à {se.heure_fin} ({se.salle_nom || 'Salle'})</li>
                    ))}
                  </ul>
                </div>
              ) : (
                <div style={{ color: '#64748b', fontSize: 13 }}>Lancez une simulation pour prévisualiser les créneaux sans conflit.</div>
              )}
            </div>
          </div>
        </div>
      ) : (
        <div style={s.twoCol}>
          <div style={s.card}>
            <div style={s.cardHeader}>Séances publiées (Registre Interop — {interopSeances.length})</div>
            <table style={s.table}>
              <thead>
                <tr>
                  <th style={s.th}>UUID</th>
                  <th style={s.th}>Version</th>
                  <th style={s.th}>Statut</th>
                  <th style={s.th}>Pointage</th>
                  <th style={s.th} />
                </tr>
              </thead>
              <tbody>
                {interopSeances.length === 0 ? (
                  <tr><td colSpan={5} style={{ ...s.td, textAlign: 'center', color: '#64748b' }}>Aucune séance publiée.</td></tr>
                ) : (
                  interopSeances.map((se) => (
                    <tr key={se.seance_uuid}>
                      <td style={s.td}><code>{se.seance_uuid.slice(0, 8)}…</code></td>
                      <td style={s.td}>v{se.version}</td>
                      <td style={s.td}><span style={s.badge}>{se.statut}</span></td>
                      <td style={s.td}>{se.etat_pointage}</td>
                      <td style={s.td}>
                        <button type="button" style={s.btnDanger} onClick={() => handleDepublier(se.seance_uuid)} disabled={busy}>Dépublier</button>
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
          <div style={s.card}>
            <div style={s.cardHeader}>Outbox Événements ({outboxEvents.length})</div>
            <table style={s.table}>
              <thead>
                <tr>
                  <th style={s.th}>Type</th>
                  <th style={s.th}>Version</th>
                  <th style={s.th}>Pull</th>
                  <th style={s.th} />
                </tr>
              </thead>
              <tbody>
                {outboxEvents.length === 0 ? (
                  <tr><td colSpan={4} style={{ ...s.td, textAlign: 'center', color: '#64748b' }}>Aucun événement outbox.</td></tr>
                ) : (
                  outboxEvents.map((ev) => (
                    <tr key={ev.event_uuid}>
                      <td style={s.td}><code>{ev.event_type}</code></td>
                      <td style={s.td}>v{ev.seance_version}</td>
                      <td style={s.td}>{ev.consomme_par_pull ? 'Acquitté' : 'En attente'}</td>
                      <td style={s.td}>
                        {!ev.consomme_par_pull && (
                          <button type="button" style={s.btnSecondary} onClick={() => handleAcquitter(ev.event_uuid)} disabled={busy}>Acquitter</button>
                        )}
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  )
}
