/**
 * Liaisons Référentiels → SYGET : le Tableau de bord du hub Référentiels
 * signale, par entrée déclarée côté registre backend (`liaison_syget`),
 * qu'elle alimente une section du Paramétrage du hub SYGET.
 */
import { describe, it, expect, afterEach, vi } from 'vitest'
import { screen, act } from '@testing-library/react'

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
