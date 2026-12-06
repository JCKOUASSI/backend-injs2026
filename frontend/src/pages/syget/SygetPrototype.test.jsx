// Prototype A1 — page de validation du rendu fragment (sélecteur + historique).
import { describe, it, expect, vi } from 'vitest'
import { render, screen, fireEvent } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'

vi.mock('../../context/AuthContext', () => ({
  useAuth: () => ({ user: { username: 'admin', role: 'ADMIN' }, isAuthenticated: true }),
}))

vi.mock('./FenetreSyget', () => ({
  default: ({ chemin, utilisateur, onNavigue }) => (
    <div data-testid="fenetre-stub" data-chemin={chemin} data-utilisateur={utilisateur}>
      <button type="button" onClick={() => onNavigue?.('/syget-app/formations/1/')}>
        simuler-navigation
      </button>
    </div>
  ),
  chargerVendorsSyget: vi.fn().mockResolvedValue(undefined),
}))

import SygetPrototype, { FENETRES_PROTOTYPE } from './SygetPrototype.jsx'

const rendre = (route = '/syget/prototype') =>
  render(
    <MemoryRouter initialEntries={[route]}>
      <SygetPrototype />
    </MemoryRouter>,
  )

describe('SygetPrototype — page de validation A1', () => {
  it('ouvre la fenêtre Accueil par défaut', () => {
    rendre()
    const stub = screen.getByTestId('fenetre-stub')
    expect(stub.dataset.chemin).toBe('/syget-app/accueil/')
    expect(stub.dataset.utilisateur).toBe('admin')
  })

  it('sélecteur : chaque fenêtre représentative est ouvrable', () => {
    rendre()
    const bouton = screen.getByRole('tab', { name: 'Paramétrage (4 onglets, CRUD)' })
    fireEvent.click(bouton)
    expect(screen.getByTestId('fenetre-stub').dataset.chemin).toBe('/syget-app/parametrage/')
    expect(bouton.getAttribute('aria-selected')).toBe('true')
  })

  it('couvre les cas du cahier de validation A1 (formulaires, htmx, exports, audit)', () => {
    const chemins = FENETRES_PROTOTYPE.map((f) => f.chemin)
    expect(chemins).toContain('/syget-app/formations/1/') // formulaires complexes
    expect(chemins).toContain('/syget-app/seances/groupe/1/') // htmx + export
    expect(chemins).toContain('/syget-app/livrables/') // exports PDF/Excel
    expect(chemins).toContain('/syget-app/injs-lmd/synchronisation/') // outbox Présences QR
  })

  it('URL ?chemin= respectée (historique arrière/avant navigateur)', () => {
    rendre('/syget/prototype?chemin=%2Fsyget-app%2Fsimulation%2F')
    expect(screen.getByTestId('fenetre-stub').dataset.chemin).toBe('/syget-app/simulation/')
  })

  it('navigation interne du fragment → synchronisation de l’URL React', () => {
    rendre()
    fireEvent.click(screen.getByRole('button', { name: 'simuler-navigation' }))
    // L'URL effective renvoyée par le proxy (X-SYGET-Fragment-URL) est
    // préfixée /syget-app/ par FenetreSyget puis portée dans ?chemin=.
    expect(screen.getByTestId('fenetre-stub').dataset.chemin).toBe('/syget-app/formations/1/')
  })
})
