import { useMemo } from 'react'
import { useSearchParams } from 'react-router-dom'

const TAB_TO_EPDT_PATH = {
  accueil: '/syget-app/accueil/',
  formations: '/syget-app/formations/',
  auditeurs: '/syget-app/auditeurs/',
  formateurs: '/syget-app/formations/formateurs/',
  parametrage: '/syget-app/parametrage/',
  simulation: '/syget-app/simulation/',
  administration: '/syget-app/admin/',
}

export default function SygetHub() {
  const [searchParams] = useSearchParams()
  const rawTab = searchParams.get('tab') || 'accueil'
  const activeTab = TAB_TO_EPDT_PATH[rawTab] ? rawTab : 'accueil'

  const iframeSrc = useMemo(() => TAB_TO_EPDT_PATH[activeTab], [activeTab])

  return (
    <div style={{ width: '100%', height: 'calc(100vh - 64px)', background: '#f4f7fa' }}>
      <iframe
        key={iframeSrc}
        src={iframeSrc}
        title={`SYGET - ${activeTab}`}
        style={{
          width: '100%',
          height: '100%',
          border: 'none',
          display: 'block',
          background: '#f4f7fa',
        }}
      />
    </div>
  )
}
