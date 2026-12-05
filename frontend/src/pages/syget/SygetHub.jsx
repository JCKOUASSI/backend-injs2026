import { useMemo } from 'react'
import { Link, useLocation, useSearchParams } from 'react-router-dom'
import { useAuth } from '../../context/AuthContext'

/**
 * Onglets du hub, alignés un à un sur la navigation réelle d'epdtinjs.
 *
 * Référence : la barre latérale `epdtinjs/templates/base.html` (8 entrées) **et**
 * les accès rapides de `templates/home/index.html` ainsi que
 * `apps/parametrage/templates/parametrage/index.html`, qui sont les pages
 * réellement mises en avant par SYGET. L'export d'audit
 * `Audit-SYGET/export_menus_syget/menus_syget_injs.json` sert de contre-référence
 * (navigation principale + sous-menus par module). `libelle` reprend le titre de
 * la page SYGET correspondante ; les alias (`auditeurs`/`etudiants`,
 * `formateurs`/`enseignants`) suivent le renommage Auditeurs→Étudiants et
 * Formateurs→Enseignants porté par epdtinjs.
 *
 * Volontairement exclus, avec la raison vérifiée côté epdtinjs :
 * - `/referentiels/types/` : 302 vers `/parametrage/` — pas une page propre ;
 * - `/parametrage/#pane-parametres|lieux|referentiels|modules` : ces 4 onglets
 *   existent désormais **dans** la fenêtre Paramétrage (barre de pills + JS,
 *   ancres `#pane-*` et ancres de sections supportées) — en faire des entrées
 *   de menu distinctes reviendrait à dupliquer la même page ;
 * - `/referentiels/specialites/`, `/referentiels/grades/`, `/groupes/` : 404
 *   (formulaires `parametrage/<x>/create/` ou routes exigeant un identifiant) ;
 * - `/auditeurs/import/rapport/` : 302 vers `/auditeurs/` ;
 * - `/logout/` : sans objet, la session est portée par le SSO INJS LMD ;
 * - les entrées contextuelles de l'export (`/formations/<id>/`,
 *   `/seances/groupe/<id>/`, `/groupes/formation/<id>/`…) : elles exigent un
 *   identifiant et restent joignables en naviguant dans la fenêtre SYGET.
 */
const ONGLETS_SYGET = {
  accueil: { chemin: '/syget-app/accueil/', libelle: 'Accueil' },
  formations: { chemin: '/syget-app/formations/', libelle: 'Formations' },
  chevauchements: {
    chemin: '/syget-app/seances/chevauchements/',
    libelle: 'Chevauchements de salles',
  },
  audit: { chemin: '/syget-app/seances/audit/', libelle: 'Audit planning' },
  etudiants: { chemin: '/syget-app/auditeurs/', libelle: 'Étudiants' },
  auditeurs: { chemin: '/syget-app/auditeurs/', libelle: 'Étudiants' },
  'import-etudiants': {
    chemin: '/syget-app/auditeurs/import/',
    libelle: 'Importer des étudiants',
  },
  enseignants: { chemin: '/syget-app/formations/formateurs/', libelle: 'Enseignants' },
  formateurs: { chemin: '/syget-app/formations/formateurs/', libelle: 'Enseignants' },
  'import-enseignants': {
    chemin: '/syget-app/formations/formateurs/import/',
    libelle: 'Importer des enseignants',
  },
  parametrage: { chemin: '/syget-app/parametrage/', libelle: 'Paramétrage' },
  modules: { chemin: '/syget-app/referentiels/modules/', libelle: 'Modules — Référentiels' },
  'referentiel-injs': {
    chemin: '/syget-app/injs-lmd/referentiel/',
    libelle: 'Référentiels INJS-LMD & Géofence',
  },
  synchronisation: {
    chemin: '/syget-app/injs-lmd/synchronisation/',
    libelle: 'Synchronisation Présences QR',
  },
  simulation: { chemin: '/syget-app/simulation/', libelle: 'Simulation' },
  administration: { chemin: '/syget-app/admin/', libelle: 'Administration' },
  livrables: { chemin: '/syget-app/livrables/', libelle: 'Télécharger Livrables' },
}

/** Onglet → chemin SYGET proxifié (dérivé d'`ONGLETS_SYGET`, source unique). */
const TAB_TO_EPDT_PATH = Object.fromEntries(
  Object.entries(ONGLETS_SYGET).map(([cle, { chemin }]) => [cle, chemin]),
)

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
 *
 * Alignement : un onglet existe ici **si et seulement si** epdtinjs le met dans
 * sa propre navigation (barre latérale ou accès rapides) et répond 200 sans
 * argument d'URL. Chaque onglet ouvre la page SYGET d'origine, sans barre de
 * navigation embarquée (le proxy injecte le CSS de masquage).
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
        title={`SYGET — ${ONGLETS_SYGET[activeTab]?.libelle ?? activeTab}`}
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
