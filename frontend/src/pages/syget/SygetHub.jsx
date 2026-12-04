import { useMemo, useState } from 'react'
import { useSearchParams } from 'react-router-dom'

const TAB_TO_EPDT_PATH = {
  accueil: '/syget-app/accueil/',
  formations: '/syget-app/formations/',
  auditeurs: '/syget-app/auditeurs/',
  formateurs: '/syget-app/referentiels/formateurs/',
  parametrage: '/syget-app/parametrage/',
  simulation: '/syget-app/simulation/',
  administration: '/syget-app/admin/',
}

const TAB_LABELS = {
  accueil: 'Accueil',
  formations: 'Formations',
  auditeurs: 'Auditeurs',
  formateurs: 'Formateurs',
  parametrage: 'Paramétrage',
  simulation: 'Simulation',
  administration: 'Administration',
}

export default function SygetHub() {
  const [searchParams] = useSearchParams()
  const rawTab = searchParams.get('tab') || 'accueil'
  const activeTab = TAB_TO_EPDT_PATH[rawTab] ? rawTab : 'accueil'
  const [reloadKey, setReloadKey] = useState(0)

  const iframeSrc = useMemo(() => TAB_TO_EPDT_PATH[activeTab], [activeTab])

  return (
    <div style={{ display: 'flex', flexDirection: 'column', height: 'calc(100vh - 64px)', background: '#f8fafc' }}>
      <div
        style={{
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          padding: '8px 16px',
          background: '#0f172a',
          color: '#fff',
          fontSize: 13,
          borderBottom: '1px solid #1e293b',
          flexShrink: 0,
        }}
      >
        <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
          <span style={{ fontWeight: 800, letterSpacing: '0.03em' }}>SYGET-INJS</span>
          <span style={{ color: '#94a3b8' }}>·</span>
          <span style={{ color: '#38bdf8', fontWeight: 600 }}>{TAB_LABELS[activeTab]}</span>
          <span
            style={{
              background: '#1e293b',
              color: '#cbd5e1',
              fontSize: 11,
              padding: '2px 8px',
              borderRadius: 999,
            }}
          >
            epdtinjs connecté
          </span>
        </div>
        <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
          <button
            type="button"
            onClick={() => setReloadKey((k) => k + 1)}
            style={{
              background: '#1e293b',
              color: '#e2e8f0',
              border: '1px solid #334155',
              borderRadius: 6,
              padding: '4px 10px',
              fontSize: 12,
              cursor: 'pointer',
            }}
          >
            Actualiser
          </button>
          <a
            href={iframeSrc}
            target="_blank"
            rel="noreferrer"
            style={{
              background: '#0284c7',
              color: '#fff',
              textDecoration: 'none',
              borderRadius: 6,
              padding: '4px 10px',
              fontSize: 12,
              fontWeight: 600,
            }}
          >
            Ouvrir plein écran ↗
          </a>
        </div>
      </div>

      <iframe
        key={`${iframeSrc}-${reloadKey}`}
        src={iframeSrc}
        title={`SYGET - ${TAB_LABELS[activeTab]}`}
        style={{
          flex: 1,
          width: '100%',
          border: 'none',
          background: '#fff',
        }}
      />
    </div>
  )
}
