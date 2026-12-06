import { useCallback } from 'react'
import { useSearchParams } from 'react-router-dom'
import { useAuth } from '../../context/AuthContext'
import FenetreSyget, { chargerVendorsSyget } from './FenetreSyget'

/**
 * Prototype technique A1 — rendu « fragment » des pages SYGET sans iframe.
 *
 * Page de validation du mécanisme avant l'étape A2 (intégration du hub dans
 * le Layout INJS LMD) : sélecteur de fenêtres représentatives (contenu simple,
 * formulaires, htmx, exports), injection DOM du fragment Django, navigation
 * interne interceptée, historique navigateur synchronisé via `?chemin=`
 * (arrière/avant natifs).
 *
 * Réserves : les écrans d'administration Django/Unfold (324 routes) sont
 * exclus du prototype et feront l'objet d'un traitement spécifique documenté.
 */
const FENETRES_PROTOTYPE = [
  { id: 'accueil', libelle: 'Accueil (tableau de bord)', chemin: '/syget-app/accueil/' },
  { id: 'formations', libelle: 'Formations (liste + actions)', chemin: '/syget-app/formations/' },
  { id: 'formation-1', libelle: 'Formation détail (formulaires complexes)', chemin: '/syget-app/formations/1/' },
  { id: 'auditeurs', libelle: 'Auditeurs (liste paginée)', chemin: '/syget-app/auditeurs/' },
  { id: 'parametrage', libelle: 'Paramétrage (4 onglets, CRUD)', chemin: '/syget-app/parametrage/' },
  { id: 'planning-groupe', libelle: 'Planning séances (htmx + export)', chemin: '/syget-app/seances/groupe/1/' },
  { id: 'chevauchements', libelle: 'Chevauchements & audit', chemin: '/syget-app/seances/chevauchements/' },
  { id: 'simulation', libelle: 'Simulation (scénarios)', chemin: '/syget-app/simulation/' },
  { id: 'livrables', libelle: 'Livrables (exports PDF/Excel)', chemin: '/syget-app/livrables/' },
  { id: 'sync-injs', libelle: 'Synchronisation Présences QR (outbox)', chemin: '/syget-app/injs-lmd/synchronisation/' },
]

export default function SygetPrototype() {
  const [searchParams, setSearchParams] = useSearchParams()
  const { user } = useAuth()

  const chemin = searchParams.get('chemin') || FENETRES_PROTOTYPE[0].chemin

  const ouvrir = useCallback(
    (nouveauChemin, { remplacer = false } = {}) => {
      const params = new URLSearchParams(searchParams)
      params.set('chemin', nouveauChemin)
      setSearchParams(params, { replace: remplacer })
    },
    [searchParams, setSearchParams],
  )

  // Navigation interne du fragment → URL React (historique navigateur natif).
  const onNavigue = useCallback(
    (urlEffective) => ouvrir(urlEffective, { remplacer: true }),
    [ouvrir],
  )

  return (
    <div className="p-3" style={{ maxWidth: 1440, margin: '0 auto' }}>
      <div className="d-flex flex-wrap align-items-center gap-2 mb-3">
        <h1 className="h5 fw-bold mb-0 me-auto" style={{ color: '#0a2540' }}>
          <i className="bi bi-tools me-2" aria-hidden="true"></i>
          Prototype A1 — fenêtres SYGET injectées sans iframe
        </h1>
        <span className="badge text-bg-light border">
          <i className="bi bi-person-check me-1" aria-hidden="true"></i>
          SSO {user?.username || '—'}
        </span>
      </div>

      <div className="d-flex flex-wrap gap-1 mb-3" role="tablist" aria-label="Fenêtres du prototype">
        {FENETRES_PROTOTYPE.map((f) => (
          <button
            key={f.id}
            type="button"
            role="tab"
            aria-selected={chemin === f.chemin}
            className={`btn btn-sm rounded-pill ${chemin === f.chemin ? 'btn-primary' : 'btn-light border'}`}
            onClick={() => ouvrir(f.chemin)}
          >
            {f.libelle}
          </button>
        ))}
        <button
          type="button"
          className="btn btn-sm btn-outline-secondary rounded-pill"
          onClick={() => chargerVendorsSyget()}
          title="Précharge Bootstrap, jQuery, flatpickr et htmx"
        >
          <i className="bi bi-arrow-repeat me-1" aria-hidden="true"></i>
          Précharger vendors
        </button>
      </div>

      <div className="border rounded-3 bg-white" style={{ minHeight: '60vh' }}>
        <FenetreSyget
          key={chemin}
          chemin={chemin}
          utilisateur={user?.username || ''}
          onNavigue={onNavigue}
        />
      </div>

      <p className="text-muted small mt-2 mb-0">
        Fragment courant : <code>{chemin}</code> — navigation interne (liens,
        formulaires, 302) interceptée ; historique via <code>?chemin=</code>{' '}
        (arrière/avant navigateur). Admin Django/Unfold exclu du prototype.
      </p>
    </div>
  )
}

export { FENETRES_PROTOTYPE }
