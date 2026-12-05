/**
 * Alignement du hub SYGET sur la navigation réelle d'epdtinjs.
 *
 * L'enjeu : le hub ne doit ni **oublier** une page que SYGET met elle-même en
 * avant (barre latérale `templates/base.html`, accès rapides de
 * `templates/home/index.html` et de la page Paramétrage, journal d'audit de
 * l'export `Audit-SYGET/export_menus_syget/menus_syget_injs.json`), ni
 * **inventer** une destination qui n'existe pas côté epdtinjs (404/302 dans
 * l'iframe, ou doublon d'une page déjà servie par un onglet interne).
 *
 * Chaque destination est vérifiée trois fois :
 * 1. l'onglet ouvre bien la page SYGET proxifiée attendue ;
 * 2. l'URL est transmise en SSO (`injs_user`) — jamais d'écran de connexion ;
 * 3. l'arborescence du menu et les onglets du hub décrivent le même ensemble.
 */
import { describe, it, expect, vi } from 'vitest'
import { render } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { ARBORESCENCE } from '@/menu/arborescence'
import SygetHub from './SygetHub'

vi.mock('@/context/AuthContext', () => ({
  useAuth: () => ({ user: { username: 'agent.demo' } }),
}))

/** Onglet → page epdtinjs, avec le libellé réel de la page SYGET. */
const DESTINATIONS = {
  accueil: '/syget-app/accueil/',
  formations: '/syget-app/formations/',
  chevauchements: '/syget-app/seances/chevauchements/',
  audit: '/syget-app/seances/audit/',
  etudiants: '/syget-app/auditeurs/',
  'import-etudiants': '/syget-app/auditeurs/import/',
  enseignants: '/syget-app/formations/formateurs/',
  'import-enseignants': '/syget-app/formations/formateurs/import/',
  parametrage: '/syget-app/parametrage/',
  modules: '/syget-app/referentiels/modules/',
  'referentiel-injs': '/syget-app/injs-lmd/referentiel/',
  synchronisation: '/syget-app/injs-lmd/synchronisation/',
  simulation: '/syget-app/simulation/',
  administration: '/syget-app/admin/',
  livrables: '/syget-app/livrables/',
}

/** Alias historiques acceptés par le hub (renommage epdtinjs Auditeurs→Étudiants). */
const ALIAS = { auditeurs: 'etudiants', formateurs: 'enseignants' }

function srcIframe(ongletInitial, chemin = '/syget') {
  const { container, unmount } = render(
    <MemoryRouter initialEntries={[chemin]}>
      <SygetHub ongletInitial={ongletInitial} />
    </MemoryRouter>,
  )
  const src = container.querySelector('iframe')?.getAttribute('src')
  unmount()
  return src
}

describe('onglets du hub SYGET', () => {
  it.each(Object.entries(DESTINATIONS))(
    'l’onglet « %s » ouvre la page SYGET correspondante, en SSO',
    (onglet, attendu) => {
      const src = srcIframe(onglet)
      expect(src).toBe(`${attendu}?injs_user=agent.demo`)
    },
  )

  it('accepte les alias étudiants/auditeurs et enseignants/formateurs', () => {
    for (const [alias, canonique] of Object.entries(ALIAS)) {
      expect(srcIframe(alias)).toBe(srcIframe(canonique))
    }
  })

  it('n’ouvre jamais d’écran de connexion (SSO transparent)', () => {
    for (const onglet of Object.keys(DESTINATIONS)) {
      const src = srcIframe(onglet)
      expect(src, onglet).not.toMatch(/login|logout|accounts|connexion/i)
      // L'utilisateur INJS LMD est relayé au proxy, qui le transmet à SYGET.
      expect(src, onglet).toContain('injs_user=agent.demo')
    }
  })

  it('retombe sur l’onglet d’accueil pour un onglet inconnu', () => {
    expect(srcIframe('inexistant')).toBe(srcIframe('accueil'))
  })
})

describe('résolution par l’URL (accès direct, sans onglet imposé)', () => {
  it('résout l’onglet depuis le segment de chemin', () => {
    for (const [onglet, attendu] of Object.entries(DESTINATIONS)) {
      if (onglet === 'accueil') continue
      const src = srcIframe(null, `/syget/${onglet}`)
      expect(src, `/syget/${onglet}`).toBe(`${attendu}?injs_user=agent.demo`)
    }
  })

  it('résout l’onglet depuis le paramètre ?tab=', () => {
    expect(srcIframe(null, '/syget?tab=synchronisation')).toBe(
      `${DESTINATIONS.synchronisation}?injs_user=agent.demo`,
    )
  })
})

describe('cohérence avec le menu (arborescence)', () => {
  const section = ARBORESCENCE.find((s) => s.id === 'syget')

  it('expose une section SYGET', () => {
    expect(section, 'section syget introuvable').toBeTruthy()
  })

  it('chaque entrée du menu ouvre une page SYGET proxifiée', () => {
    for (const entree of section.enfants) {
      const src = srcIframe(null, entree.chemin)
      expect(src, `${entree.id} (${entree.chemin})`).toMatch(/^\/syget-app\//)
    }
  })

  it('le menu couvre exactement les destinations du hub', () => {
    const cheminsMenu = section.enfants.map((e) => e.chemin)
    const attendus = Object.keys(DESTINATIONS).map((o) => (o === 'accueil' ? '/syget' : `/syget/${o}`))
    expect([...cheminsMenu].sort()).toEqual([...attendus].sort())
  })

  it('chaque chemin de menu résout l’onglet homonyme du hub', () => {
    for (const entree of section.enfants) {
      const onglet = entree.chemin === '/syget' ? 'accueil' : entree.chemin.slice('/syget/'.length)
      expect(DESTINATIONS[onglet], `${entree.id} → onglet « ${onglet} »`).toBeTruthy()
      expect(srcIframe(null, entree.chemin)).toBe(`${DESTINATIONS[onglet]}?injs_user=agent.demo`)
    }
  })

  it('les accès ajoutés pour l’alignement sur epdtinjs sont bien présents', () => {
    const chemins = new Set(section.enfants.map((e) => e.chemin))
    for (const c of [
      '/syget/chevauchements',
      '/syget/audit',
      '/syget/import-etudiants',
      '/syget/import-enseignants',
      '/syget/modules',
      '/syget/referentiel-injs',
      '/syget/synchronisation',
    ]) {
      expect(chemins.has(c), c).toBe(true)
    }
  })
})

describe('destinations écartées (vérifiées côté epdtinjs)', () => {
  const section = ARBORESCENCE.find((s) => s.id === 'syget')

  it('n’expose ni redirection, ni onglet inexistant, ni page contextuelle', () => {
    // `/referentiels/types/` renvoie 302 vers `/parametrage/` ; les ancres
    // `#pane-*` de l'export d'audit n'existent pas dans le code epdtinjs ;
    // `/groupes/` et `/formations/<id>/` exigent un identifiant.
    for (const onglet of ['types', 'groupes', 'specialites', 'grades', 'logout', 'rapport']) {
      expect(srcIframe(onglet), `onglet « ${onglet} »`).toBe(srcIframe('accueil'))
    }
  })

  it('aucune entrée du menu ne pointe une ancre ou une page à identifiant', () => {
    for (const entree of section.enfants) {
      expect(entree.chemin, entree.id).not.toContain('#')
      expect(entree.chemin, entree.id).not.toMatch(/<|\/\d/)
    }
  })

  it('aucune destination ne sort du préfixe proxifié /syget-app/', () => {
    for (const onglet of Object.keys(DESTINATIONS)) {
      expect(srcIframe(onglet), onglet).toMatch(/^\/syget-app\/[^#]*\?injs_user=/)
    }
  })
})
