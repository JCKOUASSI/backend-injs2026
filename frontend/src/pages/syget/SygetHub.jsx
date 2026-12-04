import { useCallback, useEffect, useMemo, useState } from 'react'
import { useSearchParams } from 'react-router-dom'
import sygetApi from '../../services/syget'

function extractList(res) {
  const d = res?.data
  if (Array.isArray(d)) return d
  if (Array.isArray(d?.results)) return d.results
  if (Array.isArray(d?.formateurs)) return d.formateurs
  return []
}

const VALID_TABS = new Set([
  'accueil',
  'formations',
  'auditeurs',
  'formateurs',
  'parametrage',
  'simulation',
  'administration',
])

const S = {
  page: { padding: '20px 24px', maxWidth: 1420, margin: '0 auto', color: '#0f172a' },
  topBar: {
    display: 'flex',
    flexWrap: 'wrap',
    justifyContent: 'space-between',
    alignItems: 'center',
    gap: 12,
    marginBottom: 18,
  },
  h1: { margin: 0, fontSize: 24, fontWeight: 800, color: '#0f172a' },
  sub: { margin: '4px 0 0', fontSize: 13, color: '#64748b' },
  btnRow: { display: 'flex', gap: 8, flexWrap: 'wrap' },
  btnDark: {
    background: '#0f172a',
    color: '#fff',
    border: 'none',
    borderRadius: 999,
    padding: '8px 16px',
    fontSize: 13,
    fontWeight: 600,
    cursor: 'pointer',
  },
  btnBlue: {
    background: '#0284c7',
    color: '#fff',
    border: 'none',
    borderRadius: 999,
    padding: '8px 16px',
    fontSize: 13,
    fontWeight: 600,
    cursor: 'pointer',
  },
  btnGreen: {
    background: '#10b981',
    color: '#fff',
    border: 'none',
    borderRadius: 999,
    padding: '7px 14px',
    fontSize: 12,
    fontWeight: 600,
    cursor: 'pointer',
  },
  btnOutline: {
    background: '#fff',
    color: '#1e293b',
    border: '1px solid #cbd5e1',
    borderRadius: 999,
    padding: '7px 14px',
    fontSize: 12,
    fontWeight: 600,
    cursor: 'pointer',
  },
  kpiRow: {
    display: 'grid',
    gridTemplateColumns: 'repeat(auto-fit, minmax(210px, 1fr))',
    gap: 14,
    marginBottom: 20,
  },
  kpiCard: (accent) => ({
    background: '#fff',
    border: '1px solid #e2e8f0',
    borderLeft: `4px solid ${accent}`,
    borderRadius: 12,
    padding: '16px 18px',
    boxShadow: '0 1px 2px rgba(15,23,42,0.04)',
  }),
  kpiLabel: { fontSize: 11, fontWeight: 700, letterSpacing: '0.05em', color: '#64748b', textTransform: 'uppercase' },
  kpiVal: { fontSize: 28, fontWeight: 800, color: '#0f172a', marginTop: 4 },
  card: {
    background: '#fff',
    border: '1px solid #e2e8f0',
    borderRadius: 14,
    overflow: 'hidden',
    boxShadow: '0 1px 3px rgba(15,23,42,0.04)',
    marginBottom: 16,
  },
  cardHead: {
    padding: '14px 18px',
    borderBottom: '1px solid #f1f5f9',
    display: 'flex',
    justifyContent: 'space-between',
    alignItems: 'center',
    fontWeight: 700,
    fontSize: 15,
  },
  cardBody: { padding: 18 },
  table: { width: '100%', borderCollapse: 'collapse', fontSize: 13 },
  th: {
    textAlign: 'left',
    padding: '10px 12px',
    fontSize: 11,
    fontWeight: 700,
    letterSpacing: '0.04em',
    textTransform: 'uppercase',
    color: '#64748b',
    borderBottom: '1px solid #e2e8f0',
    background: '#f8fafc',
  },
  td: { padding: '11px 12px', borderBottom: '1px solid #f1f5f9', color: '#1e293b' },
  pill: (bg = '#e0f2fe', color = '#0369a1') => ({
    display: 'inline-block',
    padding: '3px 10px',
    borderRadius: 999,
    fontSize: 11,
    fontWeight: 700,
    background: bg,
    color,
  }),
  subTabs: { display: 'flex', flexWrap: 'wrap', gap: 8, marginBottom: 16 },
  subTab: (active) => ({
    padding: '7px 14px',
    borderRadius: 999,
    border: active ? '1px solid #0284c7' : '1px solid #e2e8f0',
    background: active ? '#0284c7' : '#fff',
    color: active ? '#fff' : '#334155',
    fontSize: 12,
    fontWeight: 600,
    cursor: 'pointer',
  }),
  input: {
    width: '100%',
    padding: '8px 11px',
    borderRadius: 8,
    border: '1px solid #cbd5e1',
    fontSize: 13,
    boxSizing: 'border-box',
  },
  grid2: { display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(360px, 1fr))', gap: 16 },
  quickGrid: { display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 10 },
  quickBtn: (bg, color) => ({
    background: bg,
    color,
    border: 'none',
    borderRadius: 10,
    padding: '10px 12px',
    fontSize: 12,
    fontWeight: 700,
    textAlign: 'left',
    cursor: 'pointer',
  }),
  alertOk: {
    background: '#ecfdf5',
    border: '1px solid #6ee7b7',
    color: '#065f46',
    borderRadius: 10,
    padding: '10px 14px',
    marginBottom: 14,
    fontSize: 13,
    display: 'flex',
    justifyContent: 'space-between',
  },
  alertErr: {
    background: '#fef2f2',
    border: '1px solid #fca5a5',
    color: '#991b1b',
    borderRadius: 10,
    padding: '10px 14px',
    marginBottom: 14,
    fontSize: 13,
    display: 'flex',
    justifyContent: 'space-between',
  },
}

export default function SygetHub() {
  const [searchParams, setSearchParams] = useSearchParams()
  const rawTab = searchParams.get('tab') || 'accueil'
  const activeTab = VALID_TABS.has(rawTab) ? rawTab : 'accueil'
  const goTab = (tab) => setSearchParams(tab === 'accueil' ? {} : { tab })

  const [formationSub, setFormationSub] = useState('programme')
  const [paramSub, setParamSub] = useState('salles')

  const [loading, setLoading] = useState(true)
  const [busy, setBusy] = useState(false)
  const [message, setMessage] = useState(null)
  const [error, setError] = useState(null)

  const [formations, setFormations] = useState([])
  const [modules, setModules] = useState([])
  const [typesFormation, setTypesFormation] = useState([])
  const [groupes, setGroupes] = useState([])
  const [seances, setSeances] = useState([])
  const [conflits, setConflits] = useState([])
  const [interopSeances, setInteropSeances] = useState([])
  const [outboxEvents, setOutboxEvents] = useState([])
  const [auditeurs, setAuditeurs] = useState([])
  const [formateurs, setFormateurs] = useState([])
  const [salles, setSalles] = useState([])

  // Formulaires interactifs
  const [newGroupe, setNewGroupe] = useState({ formation: '', nom: '', type_groupe: 'GROUPE' })
  const [newSeance, setNewSeance] = useState({
    groupe: '',
    module: '',
    date: new Date().toISOString().slice(0, 10),
    heure_debut: '08:00',
    heure_fin: '12:00',
    duree_minutes: 240,
    site_nom: 'Campus INJS Marcory',
    batiment_nom: 'Bâtiment A',
    salle_nom: 'Salle A101',
    formateur_nom: '',
    formateur_prenom: '',
  })
  const [simHyp, setSimHyp] = useState({
    effectif: 40,
    tailleMaxGroupe: 25,
    volumeHoraireGroupe: 48,
    dureeCreneau: 4,
    seancesParJour: 2,
    sallesActives: 6,
    margePct: 20,
  })
  const [genForm, setGenForm] = useState({
    groupe: '',
    module: '',
    date_debut: new Date().toISOString().slice(0, 10),
    heure_debut: '08:00',
    heure_fin: '12:00',
    nb_seances: 4,
    salle_nom: 'Salle A101',
  })
  const [genResult, setGenResult] = useState(null)

  const loadAll = useCallback(async () => {
    setLoading(true)
    setError(null)
    try {
      const [fRes, mRes, tRes, gRes, sRes, cRes, iRes, oRes, aRes, foRes, saRes] = await Promise.all([
        sygetApi.getFormations(),
        sygetApi.getModules(),
        sygetApi.getTypesFormation(),
        sygetApi.getGroupes(),
        sygetApi.getSeances(),
        sygetApi.getConflits(),
        sygetApi.getInteropSeances(),
        sygetApi.getOutboxEvents(false),
        sygetApi.getAuditeursInjs(),
        sygetApi.getFormateursInjs(),
        sygetApi.getSallesInjs(),
      ])
      setFormations(extractList(fRes))
      setModules(extractList(mRes))
      setTypesFormation(extractList(tRes))
      setGroupes(extractList(gRes))
      setSeances(extractList(sRes))
      setConflits(cRes?.data?.conflits || [])
      setInteropSeances(iRes?.data?.seances || [])
      setOutboxEvents(oRes?.data?.evenements || [])
      setAuditeurs(extractList(aRes))
      setFormateurs(extractList(foRes))
      setSalles(extractList(saRes))
    } catch (err) {
      setError(err?.response?.data?.message || err?.message || 'Erreur de chargement SYGET.')
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    loadAll()
  }, [loadAll])

  // Calculs temps réel du simulateur de dimensionnement (écran 10 SYGET-INJS)
  const simDiag = useMemo(() => {
    const eff = Math.max(1, Number(simHyp.effectif) || 1)
    const maxG = Math.max(1, Number(simHyp.tailleMaxGroupe) || 25)
    const vol = Math.max(1, Number(simHyp.volumeHoraireGroupe) || 48)
    const creneau = Math.max(1, Number(simHyp.dureeCreneau) || 4)
    const spj = Math.max(1, Number(simHyp.seancesParJour) || 2)
    const nbSalles = Math.max(1, Number(simHyp.sallesActives) || 6)
    const marge = Math.max(0, Number(simHyp.margePct) || 0)

    const groupesRequis = Math.ceil(eff / maxG)
    const seancesParGroupe = Math.ceil(vol / creneau)
    const totalSeances = groupesRequis * seancesParGroupe
    const joursMin = Math.ceil(seancesParGroupe / spj)
    const joursAvecMarge = (joursMin * (1 + marge / 100)).toFixed(1)
    const tauxOccupation = Math.min(100, Math.round((groupesRequis / nbSalles) * 1000) / 10)
    const faisable = groupesRequis <= nbSalles
    return { groupesRequis, seancesParGroupe, totalSeances, joursMin, joursAvecMarge, tauxOccupation, faisable }
  }, [simHyp])

  const handleSync = async () => {
    setBusy(true)
    setError(null)
    try {
      const res = await sygetApi.syncReferentiels()
      const sync = res?.data?.sync
      setMessage(`Référentiels synchronisés — Formations : +${sync?.formations?.created || 0}, Modules : +${sync?.modules?.created || 0}.`)
      await loadAll()
    } catch {
      setError('Échec de la synchronisation des référentiels.')
    } finally {
      setBusy(false)
    }
  }

  const handleCreateGroupe = async (e) => {
    e.preventDefault()
    if (!newGroupe.formation || !newGroupe.nom.trim()) return
    setBusy(true)
    try {
      await sygetApi.createGroupe({
        formation: Number(newGroupe.formation),
        nom: newGroupe.nom.trim(),
        type_groupe: newGroupe.type_groupe,
      })
      setNewGroupe({ formation: '', nom: '', type_groupe: 'GROUPE' })
      setMessage('Groupe pédagogique créé.')
      await loadAll()
    } catch {
      setError('Impossible de créer le groupe.')
    } finally {
      setBusy(false)
    }
  }

  const handleCreateSeance = async (e) => {
    e.preventDefault()
    if (!newSeance.groupe || !newSeance.module) return
    setBusy(true)
    try {
      await sygetApi.createSeance({
        ...newSeance,
        groupe: Number(newSeance.groupe),
        module: Number(newSeance.module),
        duree_minutes: Number(newSeance.duree_minutes) || 240,
      })
      setMessage('Séance ajoutée au planning.')
      await loadAll()
    } catch {
      setError('Impossible de créer la séance.')
    } finally {
      setBusy(false)
    }
  }

  const handleGenerer = async (dryRun) => {
    if (!genForm.groupe || !genForm.module) {
      setError('Choisissez un groupe et un module pour lancer le moteur.')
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
        nb_seances: Number(genForm.nb_seances) || 4,
        salle_nom: genForm.salle_nom,
        dry_run: dryRun,
      })
      setGenResult(res?.data)
      setMessage(
        dryRun
          ? `Simulation : ${res?.data?.nb_planifiees} séances proposées (${res?.data?.nb_conflits_evites} conflits évités).`
          : `Génération réussie : ${res?.data?.nb_planifiees} séances créées.`
      )
      if (!dryRun) await loadAll()
    } catch {
      setError('Erreur lors de la génération automatique.')
    } finally {
      setBusy(false)
    }
  }

  const handlePublierSeance = async (id) => {
    setBusy(true)
    try {
      const res = await sygetApi.publierSeance(id)
      setMessage(`Séance publiée (v${res?.data?.version}) — UUID ${res?.data?.seance_uuid}`)
      await loadAll()
    } catch (err) {
      setError(err?.response?.data?.message || 'Publication impossible.')
    } finally {
      setBusy(false)
    }
  }

  const handleDepublier = async (uuid) => {
    setBusy(true)
    try {
      await sygetApi.depublierSeance(uuid, 'Dépublication SYGET')
      setMessage(`Séance ${uuid.slice(0, 8)}… dépubliée.`)
      await loadAll()
    } catch (err) {
      setError(err?.response?.data?.message || 'Dépublication refusée.')
    } finally {
      setBusy(false)
    }
  }

  const handleAcquitter = async (eventUuid) => {
    setBusy(true)
    try {
      await sygetApi.acquitterEvent(eventUuid)
      setMessage(`Événement ${eventUuid.slice(0, 8)}… acquitté.`)
      await loadAll()
    } catch {
      setError('Échec acquittement.')
    } finally {
      setBusy(false)
    }
  }

  return (
    <div style={S.page}>
      {message && (
        <div style={S.alertOk}>
          <span>{message}</span>
          <button type="button" style={{ background: 'none', border: 'none', cursor: 'pointer' }} onClick={() => setMessage(null)}>✕</button>
        </div>
      )}
      {error && (
        <div style={S.alertErr}>
          <span>{error}</span>
          <button type="button" style={{ background: 'none', border: 'none', cursor: 'pointer' }} onClick={() => setError(null)}>✕</button>
        </div>
      )}

      {/* 1. ACCUEIL / TABLEAU DE BORD SYGET */}
      {activeTab === 'accueil' && (
        <>
          <div style={S.topBar}>
            <div>
              <h1 style={S.h1}>Tableau de bord SYGET-INJS</h1>
              <p style={S.sub}>Aperçu de votre activité de planification des emplois du temps</p>
            </div>
            <div style={S.btnRow}>
              <button type="button" style={S.btnOutline} onClick={handleSync} disabled={busy}>
                <i className="bi bi-arrow-repeat" style={{ marginRight: 6 }} />
                Synchroniser INJS LMD
              </button>
              <button type="button" style={S.btnDark} onClick={() => goTab('formations')}>
                + Nouvelle formation / planning
              </button>
            </div>
          </div>

          <div style={S.kpiRow}>
            <div style={S.kpiCard('#2563eb')}>
              <div style={S.kpiLabel}>Formations</div>
              <div style={S.kpiVal}>{formations.length}</div>
            </div>
            <div style={S.kpiCard('#10b981')}>
              <div style={S.kpiLabel}>Auditeurs</div>
              <div style={S.kpiVal}>{auditeurs.length}</div>
            </div>
            <div style={S.kpiCard('#8b5cf6')}>
              <div style={S.kpiLabel}>Groupes</div>
              <div style={S.kpiVal}>{groupes.length}</div>
            </div>
            <div style={S.kpiCard('#f59e0b')}>
              <div style={S.kpiLabel}>Séances planifiées</div>
              <div style={S.kpiVal}>{seances.length}</div>
            </div>
          </div>

          <div style={{ display: 'grid', gridTemplateColumns: 'minmax(0, 2fr) minmax(300px, 1fr)', gap: 16 }}>
            <div style={S.card}>
              <div style={S.cardHead}>
                <span>Formations récentes</span>
                <button type="button" style={S.pill('#e0f2fe', '#0284c7')} onClick={() => goTab('formations')}>
                  Voir tout
                </button>
              </div>
              <table style={S.table}>
                <thead>
                  <tr>
                    <th style={S.th}>Intitulé</th>
                    <th style={S.th}>Type</th>
                    <th style={S.th}>Vague / Filière</th>
                  </tr>
                </thead>
                <tbody>
                  {formations.slice(0, 8).map((f) => (
                    <tr key={f.id}>
                      <td style={S.td}>{f.intitule}</td>
                      <td style={S.td}><span style={S.pill()}>{f.type_formation_code}</span></td>
                      <td style={S.td}>{f.vague || '—'}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            <div>
              <div style={S.card}>
                <div style={S.cardHead}>Accès rapides</div>
                <div style={{ ...S.cardBody, ...S.quickGrid }}>
                  <button type="button" style={S.quickBtn('#eff6ff', '#1d4ed8')} onClick={() => goTab('formations')}>Formations</button>
                  <button type="button" style={S.quickBtn('#ecfdf5', '#047857')} onClick={() => goTab('auditeurs')}>Liste auditeurs</button>
                  <button type="button" style={S.quickBtn('#f5f3ff', '#6d28d9')} onClick={() => goTab('formateurs')}>Formateurs</button>
                  <button type="button" style={S.quickBtn('#fff7ed', '#c2410c')} onClick={() => goTab('parametrage')}>Paramétrage</button>
                  <button type="button" style={S.quickBtn('#ecfeff', '#0e7490')} onClick={() => goTab('simulation')}>Simulation</button>
                  <button
                    type="button"
                    style={S.quickBtn('#fef2f2', '#b91c1c')}
                    onClick={() => {
                      setFormationSub('chevauchements')
                      goTab('formations')
                    }}
                  >
                    Chevauchements ({conflits.length})
                  </button>
                </div>
              </div>

              <div style={S.card}>
                <div style={S.cardHead}>Paramètres par défaut</div>
                <div style={{ ...S.cardBody, fontSize: 13, lineHeight: 1.7 }}>
                  <div><strong>Max auditeurs / groupe :</strong> 25</div>
                  <div>Session matin : 08:00 - 12:00 | Après-midi : 13:00 - 17:00</div>
                  <div style={{ color: '#0284c7', fontWeight: 600 }}>Jours actifs : Lun · Mar · Mer · Jeu · Ven</div>
                </div>
              </div>

              <div style={S.card}>
                <div style={S.cardHead}>Référentiels actifs</div>
                <div style={{ ...S.cardBody, display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', textAlign: 'center' }}>
                  <div><div style={{ fontSize: 20, fontWeight: 800, color: '#2563eb' }}>{typesFormation.length}</div><div style={{ fontSize: 11, color: '#64748b' }}>Types</div></div>
                  <div><div style={{ fontSize: 20, fontWeight: 800, color: '#10b981' }}>{modules.length}</div><div style={{ fontSize: 11, color: '#64748b' }}>Modules</div></div>
                  <div><div style={{ fontSize: 20, fontWeight: 800, color: '#f59e0b' }}>{salles.length}</div><div style={{ fontSize: 11, color: '#64748b' }}>Salles</div></div>
                  <div><div style={{ fontSize: 20, fontWeight: 800, color: '#8b5cf6' }}>{interopSeances.length}</div><div style={{ fontSize: 11, color: '#64748b' }}>Publiées</div></div>
                </div>
              </div>
            </div>
          </div>
        </>
      )}

      {/* 2. FORMATIONS (Programme / Groupes / Planning des séances / Chevauchements & Audit) */}
      {activeTab === 'formations' && (
        <>
          <div style={S.topBar}>
            <div>
              <h1 style={S.h1}>Formations, Groupes & Planning des séances</h1>
              <p style={S.sub}>Programme pédagogique, répartition en groupes, planning et contrôle des chevauchements</p>
            </div>
          </div>

          <div style={S.subTabs}>
            {[
              { id: 'programme', label: `1. Programme & Formations (${formations.length})` },
              { id: 'groupes', label: `2. Groupes pédagogiques (${groupes.length})` },
              { id: 'seances', label: `3. Planning des séances (${seances.length})` },
              { id: 'chevauchements', label: `4. Chevauchements & Audit (${conflits.length})` },
            ].map((st) => (
              <button key={st.id} type="button" style={S.subTab(formationSub === st.id)} onClick={() => setFormationSub(st.id)}>
                {st.label}
              </button>
            ))}
          </div>

          {formationSub === 'programme' && (
            <div style={S.card}>
              <div style={S.cardHead}>Programme des Formations & Modules</div>
              <table style={S.table}>
                <thead>
                  <tr>
                    <th style={S.th}>Formation</th>
                    <th style={S.th}>Type</th>
                    <th style={S.th}>Vague / Filière</th>
                  </tr>
                </thead>
                <tbody>
                  {formations.map((f) => (
                    <tr key={f.id}>
                      <td style={S.td}><strong>{f.intitule}</strong></td>
                      <td style={S.td}><span style={S.pill()}>{f.type_formation_code}</span></td>
                      <td style={S.td}>{f.vague || '—'}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}

          {formationSub === 'groupes' && (
            <div style={S.grid2}>
              <div style={S.card}>
                <div style={S.cardHead}>Créer un groupe pédagogique</div>
                <form style={{ ...S.cardBody, display: 'flex', flexDirection: 'column', gap: 10 }} onSubmit={handleCreateGroupe}>
                  <select style={S.input} value={newGroupe.formation} onChange={(e) => setNewGroupe({ ...newGroupe, formation: e.target.value })} required>
                    <option value="">— Choisir une formation —</option>
                    {formations.map((f) => <option key={f.id} value={f.id}>{f.intitule}</option>)}
                  </select>
                  <input type="text" style={S.input} placeholder="Nom du groupe (ex: A3_GROUPE1)" value={newGroupe.nom} onChange={(e) => setNewGroupe({ ...newGroupe, nom: e.target.value })} required />
                  <button type="submit" style={S.btnDark} disabled={busy}>Créer le groupe</button>
                </form>
              </div>
              <div style={S.card}>
                <div style={S.cardHead}>Groupes pédagogiques ({groupes.length})</div>
                <div style={S.cardBody}>
                  {groupes.length === 0 ? (
                    <div style={{ color: '#64748b', fontSize: 13 }}>Aucun groupe configuré.</div>
                  ) : (
                    groupes.map((g) => (
                      <div key={g.id} style={{ border: '1px solid #e2e8f0', borderRadius: 10, padding: 12, marginBottom: 10 }}>
                        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                          <strong>{g.nom}</strong>
                          <span style={S.pill()}>{g.type_groupe}</span>
                        </div>
                        <div style={{ fontSize: 12, color: '#64748b', marginTop: 4 }}>{g.formation_intitule}</div>
                        <div style={{ marginTop: 8, display: 'flex', gap: 8 }}>
                          <button type="button" style={S.btnBlue} onClick={() => setFormationSub('seances')}>Voir Planning</button>
                        </div>
                      </div>
                    ))
                  )}
                </div>
              </div>
            </div>
          )}

          {formationSub === 'seances' && (
            <div style={S.grid2}>
              <div style={S.card}>
                <div style={S.cardHead}>+ Ajouter une séance</div>
                <form style={{ ...S.cardBody, display: 'flex', flexDirection: 'column', gap: 10 }} onSubmit={handleCreateSeance}>
                  <select style={S.input} value={newSeance.groupe} onChange={(e) => setNewSeance({ ...newSeance, groupe: e.target.value })} required>
                    <option value="">— Groupe —</option>
                    {groupes.map((g) => <option key={g.id} value={g.id}>{g.nom} ({g.formation_intitule})</option>)}
                  </select>
                  <select style={S.input} value={newSeance.module} onChange={(e) => setNewSeance({ ...newSeance, module: e.target.value })} required>
                    <option value="">— Module —</option>
                    {modules.map((m) => <option key={m.id} value={m.id}>{m.titre}</option>)}
                  </select>
                  <input type="date" style={S.input} value={newSeance.date} onChange={(e) => setNewSeance({ ...newSeance, date: e.target.value })} required />
                  <div style={{ display: 'flex', gap: 8 }}>
                    <input type="time" style={S.input} value={newSeance.heure_debut} onChange={(e) => setNewSeance({ ...newSeance, heure_debut: e.target.value })} required />
                    <input type="time" style={S.input} value={newSeance.heure_fin} onChange={(e) => setNewSeance({ ...newSeance, heure_fin: e.target.value })} required />
                  </div>
                  <input type="text" style={S.input} placeholder="Salle allouée" value={newSeance.salle_nom} onChange={(e) => setNewSeance({ ...newSeance, salle_nom: e.target.value })} />
                  <input type="text" style={S.input} placeholder="Formateur" value={newSeance.formateur_nom} onChange={(e) => setNewSeance({ ...newSeance, formateur_nom: e.target.value })} />
                  <button type="submit" style={S.btnDark} disabled={busy}>Enregistrer la séance</button>
                </form>
              </div>
              <div style={S.card}>
                <div style={S.cardHead}>
                  <span>Planning des séances ({seances.length})</span>
                  <span style={S.pill('#dcfce7', '#15803d')}>{conflits.length} conflit détecté</span>
                </div>
                <table style={S.table}>
                  <thead>
                    <tr>
                      <th style={S.th}>Date</th>
                      <th style={S.th}>Créneau</th>
                      <th style={S.th}>Module</th>
                      <th style={S.th}>Salle</th>
                      <th style={S.th}>Publication</th>
                    </tr>
                  </thead>
                  <tbody>
                    {seances.length === 0 ? (
                      <tr><td colSpan={5} style={{ ...S.td, textAlign: 'center', color: '#64748b' }}>Aucune séance planifiée.</td></tr>
                    ) : (
                      seances.map((se) => (
                        <tr key={se.id}>
                          <td style={S.td}>{se.date}</td>
                          <td style={S.td}>{se.heure_debut?.slice(0, 5)} - {se.heure_fin?.slice(0, 5)}</td>
                          <td style={S.td}>{se.module_titre}</td>
                          <td style={S.td}><span style={S.pill()}>{se.salle_nom || '—'}</span></td>
                          <td style={S.td}>
                            <button type="button" style={S.btnGreen} onClick={() => handlePublierSeance(se.id)} disabled={busy}>Publier</button>
                          </td>
                        </tr>
                      ))
                    )}
                  </tbody>
                </table>
              </div>
            </div>
          )}

          {formationSub === 'chevauchements' && (
            <div style={S.card}>
              <div style={S.cardHead}>Contrôle de non-collision des salles et formateurs</div>
              <div style={S.cardBody}>
                {conflits.length === 0 ? (
                  <div style={S.alertOk}>
                    <span>✓ Aucun chevauchement de salle ni de formateur détecté sur les {seances.length} séances planifiées.</span>
                  </div>
                ) : (
                  <table style={S.table}>
                    <thead>
                      <tr>
                        <th style={S.th}>Date</th>
                        <th style={S.th}>Types</th>
                        <th style={S.th}>Groupes</th>
                        <th style={S.th}>Salle</th>
                      </tr>
                    </thead>
                    <tbody>
                      {conflits.map((c, idx) => (
                        <tr key={idx}>
                          <td style={S.td}>{c.date}</td>
                          <td style={S.td}><span style={S.pill('#fee2e2', '#b91c1c')}>{(c.types || []).join(', ')}</span></td>
                          <td style={S.td}>{c.groupe_1} / {c.groupe_2}</td>
                          <td style={S.td}>{c.salle || '—'}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                )}
              </div>
            </div>
          )}
        </>
      )}

      {/* 3. AUDITEURS */}
      {activeTab === 'auditeurs' && (
        <>
          <div style={S.topBar}>
            <div>
              <h1 style={S.h1}>Auditeurs</h1>
              <p style={S.sub}>Répertoire des auditeurs enregistrés dans INJS LMD ({auditeurs.length} affichés)</p>
            </div>
          </div>
          <div style={S.card}>
            <table style={S.table}>
              <thead>
                <tr>
                  <th style={S.th}>N° Inscription / Matricule</th>
                  <th style={S.th}>Nom</th>
                  <th style={S.th}>Prénom(s)</th>
                  <th style={S.th}>Grade</th>
                  <th style={S.th}>Téléphone</th>
                </tr>
              </thead>
              <tbody>
                {auditeurs.length === 0 ? (
                  <tr><td colSpan={5} style={{ ...S.td, textAlign: 'center', color: '#64748b' }}>Aucun auditeur chargé.</td></tr>
                ) : (
                  auditeurs.map((a, idx) => (
                    <tr key={a.id || idx}>
                      <td style={S.td}><code>{a.matricule || a.numero || '—'}</code></td>
                      <td style={S.td}><strong>{a.nom || '—'}</strong></td>
                      <td style={S.td}>{a.prenom || '—'}</td>
                      <td style={S.td}><span style={S.pill()}>{a.grade || '—'}</span></td>
                      <td style={S.td}>{a.telephone || a.telephone_1 || '—'}</td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        </>
      )}

      {/* 4. FORMATEURS */}
      {activeTab === 'formateurs' && (
        <>
          <div style={S.topBar}>
            <div>
              <h1 style={S.h1}>Formateurs</h1>
              <p style={S.sub}>Référentiel global des formateurs et spécialités d'enseignement ({formateurs.length})</p>
            </div>
          </div>
          <div style={S.card}>
            <table style={S.table}>
              <thead>
                <tr>
                  <th style={S.th}>Numéro / Badge</th>
                  <th style={S.th}>Nom</th>
                  <th style={S.th}>Prénom</th>
                  <th style={S.th}>E-mail</th>
                  <th style={S.th}>Organisation</th>
                </tr>
              </thead>
              <tbody>
                {formateurs.length === 0 ? (
                  <tr><td colSpan={5} style={{ ...S.td, textAlign: 'center', color: '#64748b' }}>Aucun formateur référencé.</td></tr>
                ) : (
                  formateurs.map((f, idx) => (
                    <tr key={f.id || idx}>
                      <td style={S.td}><code>{f.numero_badge || f.numero || '—'}</code></td>
                      <td style={S.td}><strong>{f.nom || '—'}</strong></td>
                      <td style={S.td}>{f.prenom || '—'}</td>
                      <td style={S.td}>{f.email || '—'}</td>
                      <td style={S.td}>{f.organisation || 'INJS Abidjan'}</td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        </>
      )}

      {/* 5. PARAMÉTRAGE */}
      {activeTab === 'parametrage' && (
        <>
          <div style={S.topBar}>
            <div>
              <h1 style={S.h1}>Paramétrage général, Lieux, Grades, Vagues & Modules</h1>
              <p style={S.sub}>Configuration du moteur d'allocation et des référentiels SYGET</p>
            </div>
          </div>

          <div style={S.subTabs}>
            {[
              { id: 'planning', label: '1. Paramètres Planning' },
              { id: 'salles', label: `2. Sites, Bâtiments & Salles (${salles.length})` },
              { id: 'grades', label: `3. Types de formation (${typesFormation.length})` },
              { id: 'modules', label: `4. Modules & Volumes (${modules.length})` },
            ].map((st) => (
              <button key={st.id} type="button" style={S.subTab(paramSub === st.id)} onClick={() => setParamSub(st.id)}>
                {st.label}
              </button>
            ))}
          </div>

          {paramSub === 'salles' && (
            <div style={S.card}>
              <table style={S.table}>
                <thead>
                  <tr>
                    <th style={S.th}>Site</th>
                    <th style={S.th}>Bâtiment</th>
                    <th style={S.th}>Salle</th>
                    <th style={S.th}>Capacité</th>
                    <th style={S.th}>Statut</th>
                  </tr>
                </thead>
                <tbody>
                  {salles.length === 0 ? (
                    <tr><td colSpan={5} style={{ ...S.td, textAlign: 'center', color: '#64748b' }}>Aucune salle chargée.</td></tr>
                  ) : (
                    salles.map((sa, idx) => (
                      <tr key={sa.id || idx}>
                        <td style={S.td}>{sa.site_nom || sa.site || 'Campus INJS Marcory'}</td>
                        <td style={S.td}>{sa.batiment_nom || sa.batiment || '—'}</td>
                        <td style={S.td}><strong>{sa.nom || sa.libelle}</strong></td>
                        <td style={S.td}><span style={S.pill()}>{sa.capacite || 30} places</span></td>
                        <td style={S.td}><span style={S.pill('#dcfce7', '#15803d')}>Actif</span></td>
                      </tr>
                    ))
                  )}
                </tbody>
              </table>
            </div>
          )}

          {paramSub === 'modules' && (
            <div style={S.card}>
              <table style={S.table}>
                <thead>
                  <tr>
                    <th style={S.th}>Module</th>
                    <th style={S.th}>Spécialité</th>
                    <th style={S.th}>Statut</th>
                  </tr>
                </thead>
                <tbody>
                  {modules.slice(0, 40).map((m) => (
                    <tr key={m.id}>
                      <td style={S.td}>{m.titre}</td>
                      <td style={S.td}><span style={S.pill()}>{m.specialite_code}</span></td>
                      <td style={S.td}><span style={S.pill('#dcfce7', '#15803d')}>Actif</span></td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}

          {(paramSub === 'planning' || paramSub === 'grades') && (
            <div style={S.kpiRow}>
              <div style={S.kpiCard('#2563eb')}><div style={S.kpiLabel}>Poids Écart Capacité</div><div style={S.kpiVal}>10</div></div>
              <div style={S.kpiCard('#8b5cf6')}><div style={S.kpiLabel}>Poids Rotation Module</div><div style={S.kpiVal}>2</div></div>
              <div style={S.kpiCard('#10b981')}><div style={S.kpiLabel}>Poids Équilibrage Global</div><div style={S.kpiVal}>1</div></div>
              <div style={S.kpiCard('#f59e0b')}><div style={S.kpiLabel}>Plafond Séances / Jour</div><div style={S.kpiVal}>2 séances</div></div>
            </div>
          )}
        </>
      )}

      {/* 6. SIMULATION */}
      {activeTab === 'simulation' && (
        <>
          <div style={S.topBar}>
            <div>
              <h1 style={S.h1}>Simulateur de dimensionnement des formations</h1>
              <p style={S.sub}>Estimez le nombre de groupes, l'occupation des salles et testez la génération sans conflit</p>
            </div>
          </div>

          <div style={S.grid2}>
            <div style={S.card}>
              <div style={S.cardHead}>Hypothèses du scénario simulé</div>
              <div style={{ ...S.cardBody, display: 'flex', flexDirection: 'column', gap: 10 }}>
                <label style={{ fontSize: 12, fontWeight: 600 }}>Effectif prévisionnel (auditeurs)
                  <input type="number" style={S.input} value={simHyp.effectif} onChange={(e) => setSimHyp({ ...simHyp, effectif: e.target.value })} />
                </label>
                <label style={{ fontSize: 12, fontWeight: 600 }}>Taille maximale d'un groupe
                  <input type="number" style={S.input} value={simHyp.tailleMaxGroupe} onChange={(e) => setSimHyp({ ...simHyp, tailleMaxGroupe: e.target.value })} />
                </label>
                <label style={{ fontSize: 12, fontWeight: 600 }}>Volume horaire par groupe (heures)
                  <input type="number" style={S.input} value={simHyp.volumeHoraireGroupe} onChange={(e) => setSimHyp({ ...simHyp, volumeHoraireGroupe: e.target.value })} />
                </label>
                <label style={{ fontSize: 12, fontWeight: 600 }}>Salles actives disponibles
                  <input type="number" style={S.input} value={simHyp.sallesActives} onChange={(e) => setSimHyp({ ...simHyp, sallesActives: e.target.value })} />
                </label>
                <label style={{ fontSize: 12, fontWeight: 600 }}>Marge de sécurité calendaire (%)
                  <input type="number" style={S.input} value={simHyp.margePct} onChange={(e) => setSimHyp({ ...simHyp, margePct: e.target.value })} />
                </label>
              </div>
            </div>

            <div style={S.card}>
              <div style={S.cardHead}>
                <span>Résultats & Diagnostic de faisabilité</span>
                <span style={S.pill(simDiag.faisable ? '#dcfce7' : '#fee2e2', simDiag.faisable ? '#15803d' : '#b91c1c')}>
                  {simDiag.faisable ? 'FAISABLE ✓' : 'CAPACITÉ INSUFFISANTE'}
                </span>
              </div>
              <div style={S.cardBody}>
                <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 12, marginBottom: 16 }}>
                  <div style={S.kpiCard('#8b5cf6')}>
                    <div style={S.kpiLabel}>Groupes requis</div>
                    <div style={{ fontSize: 22, fontWeight: 800, color: '#7c3aed' }}>{simDiag.groupesRequis} groupes</div>
                  </div>
                  <div style={S.kpiCard('#2563eb')}>
                    <div style={S.kpiLabel}>Total séances à placer</div>
                    <div style={{ fontSize: 22, fontWeight: 800, color: '#2563eb' }}>{simDiag.totalSeances} séances</div>
                  </div>
                  <div style={S.kpiCard('#10b981')}>
                    <div style={S.kpiLabel}>Jours ouvrés minimum</div>
                    <div style={{ fontSize: 22, fontWeight: 800, color: '#059669' }}>{simDiag.joursMin} jours</div>
                    <div style={{ fontSize: 11, color: '#64748b' }}>{simDiag.joursAvecMarge} j avec marge {simHyp.margePct}%</div>
                  </div>
                  <div style={S.kpiCard('#f59e0b')}>
                    <div style={S.kpiLabel}>Taux d'occupation salles</div>
                    <div style={{ fontSize: 22, fontWeight: 800, color: '#d97706' }}>{simDiag.tauxOccupation} %</div>
                  </div>
                </div>

                <hr style={{ border: 'none', borderTop: '1px solid #e2e8f0', margin: '14px 0' }} />
                <div style={{ fontWeight: 700, fontSize: 13, marginBottom: 8 }}>Moteur de génération automatique sans conflit</div>
                <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
                  <select style={S.input} value={genForm.groupe} onChange={(e) => setGenForm({ ...genForm, groupe: e.target.value })}>
                    <option value="">— Groupe cible —</option>
                    {groupes.map((g) => <option key={g.id} value={g.id}>{g.nom} ({g.formation_intitule})</option>)}
                  </select>
                  <select style={S.input} value={genForm.module} onChange={(e) => setGenForm({ ...genForm, module: e.target.value })}>
                    <option value="">— Module —</option>
                    {modules.map((m) => <option key={m.id} value={m.id}>{m.titre}</option>)}
                  </select>
                  <div style={S.btnRow}>
                    <button type="button" style={S.btnOutline} onClick={() => handleGenerer(true)} disabled={busy}>Simuler (dry-run)</button>
                    <button type="button" style={S.btnBlue} onClick={() => handleGenerer(false)} disabled={busy}>Générer en base</button>
                  </div>
                  {genResult && (
                    <div style={{ fontSize: 12, color: '#0369a1', background: '#f0f9ff', padding: 10, borderRadius: 8 }}>
                      {genResult.nb_planifiees} séances planifiées · {genResult.nb_conflits_evites} conflits évités
                    </div>
                  )}
                </div>
              </div>
            </div>
          </div>
        </>
      )}

      {/* 7. ADMINISTRATION & INTEROP PRÉSENCES QR */}
      {activeTab === 'administration' && (
        <>
          <div style={S.topBar}>
            <div>
              <h1 style={S.h1}>Administration Backend — Modèles SYGET & Interop Présences QR</h1>
              <p style={S.sub}>Volumétrie en base, registre canonique de publication et file Outbox</p>
            </div>
          </div>

          <div style={S.card}>
            <div style={S.cardHead}>Volumétrie des modèles SYGET intégrés</div>
            <table style={S.table}>
              <thead>
                <tr>
                  <th style={S.th}>Section applicative</th>
                  <th style={S.th}>Modèle administré</th>
                  <th style={S.th}>Volumétrie</th>
                  <th style={S.th}>Endpoint API</th>
                </tr>
              </thead>
              <tbody>
                {[
                  ['Formations', 'SygetFormation & SygetModule', `${formations.length} formations · ${modules.length} modules`, '/api/syget/formations/'],
                  ['Groupes', 'SygetGroupe', `${groupes.length} groupes`, '/api/syget/groupes/'],
                  ['Séances', 'SygetSeance', `${seances.length} séances planifiées`, '/api/syget/seances/'],
                  ['Interop Présences QR', 'SeancePublicationRegistry', `${interopSeances.length} séances publiées`, '/api/interop/seances/'],
                  ['Outbox', 'SyncOutboxEvent', `${outboxEvents.length} événements`, '/api/interop/evenements/'],
                ].map(([sec, mod, vol, url]) => (
                  <tr key={mod}>
                    <td style={S.td}><strong>{sec}</strong></td>
                    <td style={S.td}>{mod}</td>
                    <td style={S.td}>{vol}</td>
                    <td style={S.td}><code>{url}</code></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <div style={S.grid2}>
            <div style={S.card}>
              <div style={S.cardHead}>Séances publiées (Registre Interop)</div>
              <table style={S.table}>
                <thead>
                  <tr><th style={S.th}>UUID</th><th style={S.th}>Version</th><th style={S.th}>Statut</th><th style={S.th} /></tr>
                </thead>
                <tbody>
                  {interopSeances.length === 0 ? (
                    <tr><td colSpan={4} style={{ ...S.td, textAlign: 'center', color: '#64748b' }}>Aucune séance publiée.</td></tr>
                  ) : (
                    interopSeances.map((se) => (
                      <tr key={se.seance_uuid}>
                        <td style={S.td}><code>{se.seance_uuid.slice(0, 8)}…</code></td>
                        <td style={S.td}>v{se.version}</td>
                        <td style={S.td}><span style={S.pill()}>{se.statut}</span></td>
                        <td style={S.td}><button type="button" style={S.btnOutline} onClick={() => handleDepublier(se.seance_uuid)} disabled={busy}>Dépublier</button></td>
                      </tr>
                    ))
                  )}
                </tbody>
              </table>
            </div>
            <div style={S.card}>
              <div style={S.cardHead}>Outbox Événements</div>
              <table style={S.table}>
                <thead>
                  <tr><th style={S.th}>Type</th><th style={S.th}>Version</th><th style={S.th}>Pull</th><th style={S.th} /></tr>
                </thead>
                <tbody>
                  {outboxEvents.length === 0 ? (
                    <tr><td colSpan={4} style={{ ...S.td, textAlign: 'center', color: '#64748b' }}>Aucun événement.</td></tr>
                  ) : (
                    outboxEvents.map((ev) => (
                      <tr key={ev.event_uuid}>
                        <td style={S.td}><code>{ev.event_type}</code></td>
                        <td style={S.td}>v{ev.seance_version}</td>
                        <td style={S.td}>{ev.consomme_par_pull ? 'Acquitté' : 'En attente'}</td>
                        <td style={S.td}>
                          {!ev.consomme_par_pull && (
                            <button type="button" style={S.btnOutline} onClick={() => handleAcquitter(ev.event_uuid)} disabled={busy}>Acquitter</button>
                          )}
                        </td>
                      </tr>
                    ))
                  )}
                </tbody>
              </table>
            </div>
          </div>
        </>
      )}

      {loading && <div style={{ color: '#64748b', fontSize: 12, marginTop: 8 }}>Synchronisation en cours…</div>}
    </div>
  )
}
