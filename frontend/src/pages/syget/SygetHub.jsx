import { useMemo } from 'react'
import { useLocation, useSearchParams } from 'react-router-dom'

const TAB_TO_EPDT_PATH = {
  accueil: '/syget-app/accueil/',
  formations: '/syget-app/formations/',
  etudiants: '/syget-app/auditeurs/',
  auditeurs: '/syget-app/auditeurs/',
  enseignants: '/syget-app/formations/formateurs/',
  formateurs: '/syget-app/formations/formateurs/',
  parametrage: '/syget-app/parametrage/',
  simulation: '/syget-app/simulation/',
  administration: '/syget-app/admin/',
}

export default function SygetHub({ ongletInitial = 'accueil' }) {
  const location = useLocation()
  const [searchParams] = useSearchParams()

  const activeTab = useMemo(() => {
    if (ongletInitial && TAB_TO_EPDT_PATH[ongletInitial]) return ongletInitial
    const seg = location.pathname.replace(/^\/syget\/?/, '').split('/')[0]
    if (seg && TAB_TO_EPDT_PATH[seg]) return seg
    const qTab = searchParams.get('tab') || 'accueil'
    return TAB_TO_EPDT_PATH[qTab] ? qTab : 'accueil'
  }, [ongletInitial, location.pathname, searchParams])

  const iframeSrc = TAB_TO_EPDT_PATH[activeTab]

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
