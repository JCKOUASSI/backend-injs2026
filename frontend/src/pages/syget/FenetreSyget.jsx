import { useCallback, useEffect, useRef, useState } from 'react'

/**
 * FenetreSyget — hôte React du rendu « fragment » SYGET (prototype A1).
 *
 * Intégration native « Django moteur + React navigation » : la page SYGET
 * (epdtinjs) est demandée au proxy `/syget-app/…` avec l'en-tête
 * `X-INJS-LMD-FRAGMENT: 1`. Le proxy renvoie un fragment HTML (contenu
 * <main> + modales + scripts inline, CSS rescopé `.syget-fragment`,
 * librairies vendor retirées, redirections 302 déjà suivies — l'URL
 * effective revient via `X-SYGET-Fragment-URL`).
 *
 * Ce composant assure :
 *  - le chargement unique des librairies vendor (Bootstrap 5.3, jQuery,
 *    flatpickr + locale fr, htmx) et des feuilles de style associées ;
 *  - l'injection du fragment et la ré-exécution de ses scripts inline ;
 *  - l'interception de la navigation interne (liens `/syget-app/…`) et des
 *    soumissions de formulaires (POST FormData + CSRF, 302 suivis) ;
 *  - la remontée d'historique : chaque navigation appelle `onNavigue` avec
 *    le chemin SYGET effectif — l'hôte synchronise l'URL React (arrière/
 *    avant navigateur natifs) ;
 *  - le nettoyage au démontage (modales Bootstrap, styles injectés).
 *
 * Réserves prototype (document A1) : les exports passent par le gestionnaire
 * blob déjà injecté par le proxy ; les téléchargements directs (fichiers non
 * HTML/PDF) suivent le flux standard du proxy.
 */

const PREFIXE = '/syget-app'

const VENDOR_CSS = [
  { id: 'syget-bs-css', href: 'https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/css/bootstrap.min.css' },
  { id: 'syget-fp-css', href: 'https://cdn.jsdelivr.net/npm/flatpickr/dist/flatpickr.min.css' },
]

const VENDOR_JS = [
  { id: 'syget-jquery', src: 'https://code.jquery.com/jquery-3.6.0.min.js', test: () => window.jQuery },
  { id: 'syget-bootstrap', src: 'https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/js/bootstrap.bundle.min.js', test: () => window.bootstrap },
  { id: 'syget-flatpickr', src: 'https://cdn.jsdelivr.net/npm/flatpickr', test: () => window.flatpickr },
  { id: 'syget-flatpickr-fr', src: 'https://cdn.jsdelivr.net/npm/flatpickr/dist/l10n/fr.js', test: () => window.flatpickr?.l10ns?.fr },
  { id: 'syget-htmx', src: 'https://unpkg.com/htmx.org@1.9.12', test: () => window.htmx },
]

let vendorPret = null

function chargerScript({ id, src, test }) {
  if (test && test()) return Promise.resolve()
  const existant = document.getElementById(id)
  if (existant) {
    if (existant.dataset.charge === '1') return Promise.resolve()
    return new Promise((resoudre) => {
      existant.addEventListener('load', resoudre, { once: true })
      existant.addEventListener('error', resoudre, { once: true })
    })
  }
  return new Promise((resoudre) => {
    const el = document.createElement('script')
    el.id = id
    el.src = src
    el.addEventListener('load', () => {
      el.dataset.charge = '1'
      resoudre()
    })
    el.addEventListener('error', resoudre)
    // Garde-fou : CDN lent ou injoignable (tests, réseau restreint) — le
    // fragment reste injecté ; les widgets dépendants sont dégradés.
    setTimeout(resoudre, 3000)
    document.head.appendChild(el)
  })
}

export function chargerVendorsSyget() {
  // En test (jsdom sans réseau), le chargement CDN est court-circuité ; les
  // fragments restent injectables, widgets vendor dégradés.
  if (import.meta.env.MODE === 'test') return Promise.resolve()
  if (!vendorPret) {
    vendorPret = (async () => {
      for (const css of VENDOR_CSS) {
        if (!document.getElementById(css.id)) {
          const link = document.createElement('link')
          link.id = css.id
          link.rel = 'stylesheet'
          link.href = css.href
          document.head.appendChild(link)
        }
      }
      for (const js of VENDOR_JS) {
        // jQuery avant Bootstrap, flatpickr avant sa locale.
        // eslint-disable-next-line no-await-in-loop
        await chargerScript(js)
      }
      if (window.flatpickr?.l10ns?.fr) window.flatpickr.localize(window.flatpickr.l10ns.fr)
    })()
  }
  return vendorPret
}

function cookieCsrf() {
  const m = document.cookie.match(/(?:^|;\s*)csrftoken=([^;]+)/)
  return m ? decodeURIComponent(m[1]) : ''
}

export default function FenetreSyget({ chemin, utilisateur = '', onNavigue, onError, ancre = '' }) {
  const conteneurRef = useRef(null)
  const [etat, setEtat] = useState('chargement') // chargement | pret | erreur
  const [erreur, setErreur] = useState('')
  const [derniereUrl, setDerniereUrl] = useState(chemin)
  const derniereUrlRef = useRef(chemin)

  const executerScripts = useCallback((racine) => {
    const inlines = []
    racine.querySelectorAll('script').forEach((ancien) => {
      if (ancien.dataset.sygetExecuted === '1') return
      ancien.dataset.sygetExecuted = '1'
      if (!ancien.src) {
        // Scripts de page (init flatpickr, modale de confirmation, extra_js) :
        // exécutés dans UNE portée isolée par injection — les dépendances
        // inter-scripts d'une même page sont préservées (code concaténé) et
        // les `const` ne peuvent plus entrer en collision d'une navigation à
        // l'autre (« Identifier … has already been declared »).
        inlines.push(ancien.textContent)
        ancien.remove()
        return
      }
      const nouveau = document.createElement('script')
      nouveau.dataset.sygetExecuted = '1'
      nouveau.src = ancien.src
      // Un <script src> ne s'exécute que connecté au document.
      ;(ancien.isConnected ? ancien.parentNode : racine).appendChild(nouveau)
      ancien.remove()
    })
    if (inlines.length) {
      try {
        // eslint-disable-next-line no-new-func
        new Function(inlines.join('\n;\n'))()
      } catch (e) {
        // Erreur de script SYGET : journalisée, la fenêtre reste affichée.
        console.error('[FenetreSyget] script SYGET en échec :', e)
      }
    }
    if (window.htmx?.process) window.htmx.process(racine)
  }, [])

  // Défilement vers une ancre de section (liaisons Référentiels → Paramétrage) :
  // une seule fois, dès que la cible existe dans le fragment injecté.
  const ancreFaite = useRef(false)
  const defilerAncre = useCallback(() => {
    if (!ancre || ancreFaite.current) return
    const conteneur = conteneurRef.current
    if (!conteneur) return
    let cible = null
    try {
      cible = conteneur.querySelector(ancre)
    } catch {
      cible = null
    }
    if (cible) {
      ancreFaite.current = true
      cible.scrollIntoView({ behavior: 'instant', block: 'start' })
    }
  }, [ancre])

  const injecter = useCallback(
    (html, urlEffective) => {
      const conteneur = conteneurRef.current
      if (!conteneur) return
      // Purge des modales Bootstrap ouvertes d'un fragment précédent.
      document.body.classList.remove('modal-open')
      document.querySelectorAll('.modal-backdrop').forEach((b) => b.remove())
      conteneur.innerHTML = html
      executerScripts(conteneur)
      if (urlEffective && urlEffective !== derniereUrlRef.current) {
        derniereUrlRef.current = urlEffective
        setDerniereUrl(urlEffective)
        onNavigue?.(urlEffective)
      }
      setEtat('pret')
      setErreur('')
      defilerAncre()
    },
    [executerScripts, onNavigue, defilerAncre],
  )

  // L'ancre peut arriver après le premier rendu (navigation inter-hubs).
  useEffect(() => {
    if (etat === 'pret') defilerAncre()
  }, [ancre, etat, defilerAncre])

  const charger = useCallback(
    async (cheminSyget, { methode = 'GET', corps = null, jetonCsrf = '' } = {}) => {
      setEtat('chargement')
      try {
        await chargerVendorsSyget()
        const sep = cheminSyget.includes('?') ? '&' : '?'
        const sso = utilisateur ? `${sep}injs_user=${encodeURIComponent(utilisateur)}` : ''
        const entetes = { 'X-INJS-LMD-FRAGMENT': '1', Accept: 'text/html' }
        if (jetonCsrf) entetes['X-CSRFToken'] = jetonCsrf
        const res = await fetch(`${cheminSyget}${sso}`, {
          method: methode,
          headers: entetes,
          body: corps,
          credentials: 'same-origin',
          redirect: 'follow',
        })
        if (!res.ok) throw new Error(`HTTP ${res.status}`)
        const html = await res.text()
        const urlEffective = res.headers.get('X-SYGET-Fragment-URL') || cheminSyget
        injecter(html, urlEffective.startsWith('/') ? urlEffective : `/${urlEffective}`)
      } catch (e) {
        setEtat('erreur')
        setErreur(String(e?.message || e))
        onError?.(e)
      }
    },
    [utilisateur, injecter, onError],
  )

  // Chargement initial + quand l'hôte change de chemin (menu, arrière/avant).
  useEffect(() => {
    derniereUrlRef.current = chemin
    charger(chemin)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [chemin, utilisateur])

  // Interception : liens internes + formulaires (délégation sur le conteneur).
  useEffect(() => {
    const conteneur = conteneurRef.current
    if (!conteneur) return undefined

    const onClick = (event) => {
      if (event.defaultPrevented || event.button !== 0 || event.metaKey || event.ctrlKey) return
      const lien = event.target.closest?.('a[href]')
      if (!lien || !conteneur.contains(lien)) return
      const brut = lien.getAttribute('href') || ''
      if (!brut.startsWith(`${PREFIXE}/`)) return
      if (lien.closest('#syget-export-modal')) return // exports gérés par le script blob
      if (/export/i.test(brut)) return // idem : download/blob, pas une navigation
      event.preventDefault()
      charger(brut)
    }

    const onSubmit = (event) => {
      const form = event.target
      if (!(form instanceof HTMLFormElement) || !conteneur.contains(form)) return
      const action = form.getAttribute('action') || derniereUrlRef.current
      if (!action.startsWith(`${PREFIXE}/`) && !action.startsWith('/')) return
      event.preventDefault()
      const donnees = new FormData(form)
      const jeton =
        form.querySelector('input[name="csrfmiddlewaretoken"]')?.value || cookieCsrf()
      const methode = (form.getAttribute('method') || 'POST').toUpperCase()
      charger(action.startsWith('/') ? action : `${PREFIXE}/${action}`, {
        methode,
        corps: donnees,
        jetonCsrf: jeton,
      })
    }

    conteneur.addEventListener('click', onClick)
    conteneur.addEventListener('submit', onSubmit)
    return () => {
      conteneur.removeEventListener('click', onClick)
      conteneur.removeEventListener('submit', onSubmit)
    }
  }, [charger])

  // Nettoyage au démontage : styles injectés par le fragment + backdrops.
  useEffect(
    () => () => {
      document.querySelectorAll('style[data-syget-fragment]').forEach((s) => s.remove())
      document.querySelectorAll('.modal-backdrop').forEach((b) => b.remove())
      document.body.classList.remove('modal-open')
    },
    [],
  )

  return (
    <div data-testid="fenetre-syget" data-etat={etat} data-chemin={derniereUrl}>
      {etat === 'erreur' && (
        <div className="alert alert-danger" role="alert">
          Fenêtre SYGET injoignable : {erreur}
        </div>
      )}
      {etat === 'chargement' && (
        <div className="text-muted small p-3" role="status">
          Chargement de la fenêtre SYGET…
        </div>
      )}
      {/* Le conteneur reste monté : l'injection innerHTML remplace son contenu. */}
      <div ref={conteneurRef} className="syget-fragment-host" />
    </div>
  )
}
