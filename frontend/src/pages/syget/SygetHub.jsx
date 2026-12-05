import { useMemo } from 'react'
import { Link, useLocation, useSearchParams } from 'react-router-dom'
import { useAuth } from '../../context/AuthContext'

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
  livrables: '/syget-app/livrables/',
}

/**
 * Hub SYGET : menus directement accessibles, sans fenêtre de connexion.
 *
 * L'iframe SYGET (epdtinjs, via le proxy `/syget-app/`) est ouverte en SSO :
 * le proxy transmet l'utilisateur INJS LMD connecté (`injs_user`) et SYGET
 * le connecte automatiquement (middleware SSO, `INJS_LMD_SSO_TRUSTED=1`) —
 * exactement comme les autres hubs, sans écran de login intermédiaire.
 *
 * La barre native ci-dessus donne un accès direct aux autres fonctionnalités
 * INJS LMD (Présences QR, Emplois du temps, Scolarité…) : SYGET communique
 * avec Présences QR via le pont backend (`/api/presences/seances-edt/
 * syget-publiees/` + notifications de pointage vers le registre SYGET).
 */
const ACCES_DIRECTS = [
  { to: '/presences', icone: 'bi-qr-code', libelle: 'Présences QR' },
  { to: '/presences/poste', icone: 'bi-phone', libelle: 'Poste de badgeage' },
  { to: '/edt', icone: 'bi-calendar3', libelle: 'Emplois du temps' },
  { to: '/scolarite', icone: 'bi-mortarboard', libelle: 'Scolarité' },
  { to: '/get-injs-app', icone: 'bi-grid-1x2', libelle: 'GET INJS APP' },
]

export default function SygetHub({ ongletInitial = 'accueil' }) {
  const location = useLocation()
  const [searchParams] = useSearchParams()
  const { user } = useAuth()

  const activeTab = useMemo(() => {
    if (ongletInitial && TAB_TO_EPDT_PATH[ongletInitial]) return ongletInitial
    const seg = location.pathname.replace(/^\/syget\/?/, '').split('/')[0]
    if (seg && TAB_TO_EPDT_PATH[seg]) return seg
    const qTab = searchParams.get('tab') || 'accueil'
    return TAB_TO_EPDT_PATH[qTab] ? qTab : 'accueil'
  }, [ongletInitial, location.pathname, searchParams])

  // SSO : l'utilisateur connecté est transmis au proxy, qui le relaie à SYGET
  // (en-tête X-INJS-LMD-USER) — aucune fenêtre de connexion n'apparaît.
  const iframeSrc = useMemo(() => {
    const base = TAB_TO_EPDT_PATH[activeTab]
    const nom = (user?.username || '').trim()
    if (!nom) return base
    return `${base}${base.includes('?') ? '&' : '?'}injs_user=${encodeURIComponent(nom)}`
  }, [activeTab, user?.username])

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
          <Link
            key={a.to}
            to={a.to}
            className="btn btn-sm btn-outline-primary"
            style={{ borderRadius: 999 }}
          >
            <i className={`bi ${a.icone} me-1`} aria-hidden="true"></i>{a.libelle}
          </Link>
        ))}
      </nav>
      <iframe
        key={iframeSrc}
        src={iframeSrc}
        title={`SYGET - ${activeTab}`}
        style={{
          width: '100%',
          flex: 1,
          border: 'none',
          display: 'block',
          background: '#f4f7fa',
        }}
      />
    </div>
  )
}
