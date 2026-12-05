// Hub SYGET plein cadre : chaque page du hub EST la fenêtre SYGET de
// production (proxy SSO), chrome compris — aucune barre propre au hub.
import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'

vi.mock('../../context/AuthContext', () => ({
  useAuth: () => ({ user: { username: 'admin', role: 'ADMIN' }, isAuthenticated: true }),
}))

vi.mock('../../services/syget', () => ({
  default: {
    getInteropSeances: vi.fn(),
    getOutboxEvents: vi.fn(),
    depublierSeance: vi.fn(),
    acquitterEvent: vi.fn(),
  },
}))

import SygetHub, { MODULES_SYGET } from './SygetHub.jsx'
import sygetApi from '../../services/syget'

function rendre(route) {
  return render(
    <MemoryRouter initialEntries={[route]}>
      <SygetHub />
    </MemoryRouter>,
  )
}

const fenetre = (container) => container.querySelector('iframe')

describe('hub SYGET plein cadre', () => {
  beforeEach(() => {
    sygetApi.getInteropSeances.mockResolvedValue({ count: 0, seances: [] })
    sygetApi.getOutboxEvents.mockResolvedValue({ count: 0, evenements: [] })
  })

  it.each([
    ['/', '/syget-app/accueil/'],
    ['/formations', '/syget-app/formations/'],
    ['/auditeurs', '/syget-app/auditeurs/'],
    ['/formateurs', '/syget-app/formations/formateurs/'],
    ['/parametrage', '/syget-app/parametrage/'],
    ['/simulation', '/syget-app/simulation/'],
    ['/administration', '/syget-app/admin/'],
    ['/livrables', '/syget-app/livrables/'],
  ])('route /syget%s → fenêtre %s avec SSO', (_seg, chemin) => {
    const { container } = rendre(`/syget${_seg}`)
    const iframe = fenetre(container)
    expect(iframe).not.toBeNull()
    expect(iframe.getAttribute('src')).toBe(`${chemin}?injs_user=admin`)
  })

  it.each([
    ['/syget/etudiants', '/syget-app/auditeurs/'],
    ['/syget/enseignants', '/syget-app/formations/formateurs/'],
  ])('alias %s → %s', (route, chemin) => {
    const { container } = rendre(route)
    expect(fenetre(container).getAttribute('src')).toBe(`${chemin}?injs_user=admin`)
  })

  it('aucun chrome de hub : la fenêtre porte toute la navigation SYGET', () => {
    const { container } = rendre('/syget/formations')
    expect(container.querySelector('[role="tablist"]')).toBeNull()
    expect(container.querySelector('nav')).toBeNull()
    expect(container.querySelectorAll('iframe')).toHaveLength(1)
  })

  it('administration : fenêtre SYGET + panneaux natifs INJS LMD dessous', async () => {
    const { container, findByText } = rendre('/syget/administration')
    expect(fenetre(container).getAttribute('src')).toBe('/syget-app/admin/?injs_user=admin')
    expect(await findByText('Séances SYGET publiées, reçues par INJS LMD')).toBeTruthy()
    expect(await findByText('Événements SYGET en attente de consommation Présences QR')).toBeTruthy()
    expect(screen.getByRole('link', { name: /Télécharger Livrables/ })).toBeTruthy()
    expect(screen.getByRole('link', { name: /Retour INJS LMD/ })).toBeTruthy()
  })

  it('modules simples : aucun panneau natif empilé', () => {
    const { queryByText } = rendre('/syget/accueil')
    expect(queryByText('Séances SYGET publiées, reçues par INJS LMD')).toBeNull()
  })

  it('MODULES_SYGET expose les 7 modules + livrables avec leurs chemins', () => {
    expect(MODULES_SYGET).toHaveLength(8)
    expect(MODULES_SYGET.map((m) => m.id)).toEqual([
      'accueil', 'formations', 'auditeurs', 'formateurs',
      'parametrage', 'simulation', 'administration', 'livrables',
    ])
    expect(MODULES_SYGET.every((m) => m.chemin.startsWith('/syget-app/'))).toBe(true)
  })

  it('panneaux natifs : dépublication et acquittement câblés sur le service', async () => {
    sygetApi.getInteropSeances.mockResolvedValue({
      count: 1,
      seances: [
        {
          seance_uuid: 'uuid-seance-1',
          version: 2,
          statut: 'PUBLIEE',
          etat_pointage: 'AUCUN',
          contexte_academique: { formation: { intitule: 'FAC Sportifs' }, module: { titre: 'APS' } },
          programmation: { date: '2026-11-02', heure_debut: '08:00', heure_fin: '12:00' },
          enseignant: { nom: 'KOUASSI', prenom: 'Jean-Claude' },
        },
      ],
    })
    vi.stubGlobal('prompt', vi.fn().mockReturnValue('motif test'))
    const { findByRole } = rendre('/syget/administration')
    const bouton = await findByRole('button', { name: 'Dépublier' })
    bouton.click()
    await vi.waitFor(() => expect(sygetApi.depublierSeance).toHaveBeenCalledWith('uuid-seance-1', 'motif test'))
    vi.unstubAllGlobals()
  })
})
