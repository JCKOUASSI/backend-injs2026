/**
 * Liaisons Référentiels → SYGET : le Tableau de bord du hub Référentiels
 * signale, par entrée déclarée côté registre backend (`liaison_syget`),
 * qu'elle alimente une section du Paramétrage du hub SYGET.
 */
import { describe, it, expect, afterEach, vi } from 'vitest'
import { screen, act, fireEvent } from '@testing-library/react'

vi.mock('@/services/api', async (importOriginal) => {
  const actual = await importOriginal()
  const mod = await import('@/test/utils/mockApi')
  return { ...actual, default: mod.default, setSessionExpiredCallback: vi.fn() }
})

import { apiController } from '@/test/utils/mockApi'
import { renderWithProviders } from '@/test/utils/renderWithProviders'
import { flushPromises } from '@/test/utils/async'
import { makeUser } from '@/test/utils/factories'
import TableauDeBordReferentiels from '@/pages/referentiels/TableauDeBordReferentiels'

const settle = async (n = 6) => { await act(async () => { await flushPromises(n) }) }
afterEach(async () => { await settle() })

const entree = (slug, libelle, liaison) => ({
  description: '', icone: 'bi-dot', source: '', total: 2, actifs: 2,
  archives: 0, a_renseigner: 0, sans_source: 0,
  provenance_suivie: true, a_un_code: false, a_une_description: false,
  archivage_supporte: false, libelle_bouton: '',
  champs: [], selecteurs: [], champs_choix: {}, champs_numeriques: [],
  champs_dates: [], selecteurs_routes: {}, avertissement: '',
  editable: true, route_api: `/referentiels/${slug}/`,
  route_ui: `/referentiels/gestion/${slug}`,
  slug, libelle,
  ...(liaison ? { liaison_syget: liaison } : {}),
})

const catalogue = {
  categories: [
    {
      cle: 'organisation',
      libelle: 'Organisation pédagogique',
      entrees: [
        entree('vagues', 'Vagues', { section: 'Vagues', ancre: 'vagues' }),
        entree('sites', 'Sites', null),
      ],
    },
  ],
  catalogue: [],
  synthese: {
    nb_referentiels: 2, nb_referentiels_editables: 2, nb_valeurs: 4,
    nb_a_renseigner: 0, nb_sans_source: 0, nb_valeurs_tracees: 4,
    taux_tracabilite: 100,
  },
}

describe('liaison Référentiels → Paramétrage SYGET', () => {
  it('carte déclarée : badge « Alimente SYGET » vers l’ancre du hub', async () => {
    const me = makeUser('ADMIN', { username: 'refadmin' })
    apiController.setMe(me)
    apiController.setRoute('/referentiels/tableau-de-bord/', catalogue)
    renderWithProviders(<TableauDeBordReferentiels />, {
      authUser: me,
      routePattern: '/referentiels',
      initialEntries: ['/referentiels'],
    })
    await settle()
    const lien = screen.getByRole('link', { name: /Alimente SYGET › Paramétrage › Vagues/ })
    expect(lien.getAttribute('href')).toBe('/syget/parametrage#vagues')
    // Entrée sans liaison déclarée : aucun badge.
    expect(screen.queryByRole('link', { name: /Alimente SYGET › Paramétrage › Sites/ })).toBeNull()
  })
})

// Le mock d'API empile les routes d'un test à l'autre (aucun reset global) :
// la réponse du point d'alimentation est donc portée par une variable mutable,
// lue par la fonction de route enregistrée.
let reponseSync = null

describe('alimentation du Paramétrage SYGET depuis le tableau de bord', () => {
  const reponseSucces = {
    status: 'ok',
    ok: true,
    synthese: { cree: 3, mis_a_jour: 1, inchanges: 2, ignores: 0, sections_traitees: 1 },
    sections: [
      {
        slug: 'vagues', section: 'Vagues', ancre: 'vagues', recus: 6,
        cree: 3, mis_a_jour: 1, inchanges: 2, ignores: 0, total_apres: 8,
      },
    ],
  }

  const monterAvecLiaison = () => {
    const me = makeUser('ADMIN', { username: 'refadmin' })
    apiController.setMe(me)
    apiController.setRoute('/referentiels/tableau-de-bord/', catalogue)
    reponseSync = reponseSucces
    apiController.setRoute('/syget/parametrage/sync/', (chemin, corps) => (
      typeof reponseSync === 'function' ? reponseSync(chemin, corps) : reponseSync
    ))
    renderWithProviders(<TableauDeBordReferentiels />, {
      authUser: me,
      routePattern: '/referentiels',
      initialEntries: ['/referentiels'],
    })
    return me
  }

  it('liste les liaisons et pointe vers la section du Paramétrage', async () => {
    monterAvecLiaison()
    await settle()
    expect(screen.getByRole('heading', { name: /Paramétrage du hub SYGET/ })).toBeTruthy()
    const lien = screen.getByRole('link', { name: /^Vagues$/ })
    expect(lien.getAttribute('href')).toBe('/syget/parametrage#vagues')
  })

  it('le bouton pousse les référentiels et affiche le bilan par section', async () => {
    monterAvecLiaison()
    await settle()
    fireEvent.click(screen.getByRole('button', { name: /Alimenter le Paramétrage SYGET/ }))
    await settle()
    const appel = apiController.findCall('post', '/syget/parametrage/sync/')
    expect(appel).toBeTruthy()
    const retour = screen.getByRole('status')
    expect(retour.textContent).toContain('Vagues : 6 transmis')
    expect(retour.textContent).toContain('3 créé(s)')
    expect(retour.textContent).toContain('1 mis à jour')
    expect(retour.textContent).toContain('2 déjà conformes')
  })

  it('un refus de SYGET est affiché tel quel, sans crash', async () => {
    monterAvecLiaison()
    reponseSync = () => Promise.reject(
      Object.assign(new Error('refus'), { response: { data: { detail: 'SYGET injoignable (URLError).' } } }),
    )
    await settle()
    fireEvent.click(screen.getByRole('button', { name: /Alimenter le Paramétrage SYGET/ }))
    await settle()
    expect(screen.getByRole('status').textContent).toContain('SYGET injoignable (URLError).')
  })
})
