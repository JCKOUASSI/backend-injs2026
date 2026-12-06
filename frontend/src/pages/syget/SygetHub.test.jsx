// Hub SYGET — module natif d'INJS LMD (étape A2) : rendu dans le Layout
// institutionnel (posé par App.jsx), fenêtres injectées en fragments Django
// (FenetreSyget), AUCUNE iframe ni barre latérale SYGET indépendante.
import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, within, fireEvent, waitFor } from '@testing-library/react'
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
    getFormations: vi.fn(),
    getGroupes: vi.fn(),
  },
}))

// Sonde du runtime fragment : capture le chemin SYGET demandé et permet de
// simuler la navigation interne (onNavigue ← X-SYGET-Fragment-URL du proxy).
vi.mock('./FenetreSyget', () => ({
  default: ({ chemin, utilisateur, onNavigue, ancre }) => (
    <div data-testid="fenetre-syget" data-chemin={chemin} data-utilisateur={utilisateur} data-ancre={ancre || ''}>
      <button type="button" onClick={() => onNavigue?.('/syget-app/formations/3/')}>
        simuler-navigation-interne
      </button>
    </div>
  ),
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

const fenetre = () => screen.getByTestId('fenetre-syget')

describe('hub SYGET natif (A2) — fragments sans iframe, sans nav bar SYGET', () => {
  beforeEach(() => {
    sygetApi.getInteropSeances.mockResolvedValue({ count: 0, seances: [] })
    sygetApi.getOutboxEvents.mockResolvedValue({ count: 0, evenements: [] })
    sygetApi.getFormations.mockResolvedValue([])
    sygetApi.getGroupes.mockResolvedValue([])
    sygetApi.depublierSeance.mockResolvedValue({})
    sygetApi.acquitterEvent.mockResolvedValue({})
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
  ])('route /syget%s → fragment %s (SSO porté par FenetreSyget)', (_seg, chemin) => {
    rendre(`/syget${_seg}`)
    expect(fenetre().dataset.chemin).toBe(chemin)
    expect(fenetre().dataset.utilisateur).toBe('admin')
  })

  it.each([
    ['/syget/etudiants', '/syget-app/auditeurs/'],
    ['/syget/enseignants', '/syget-app/formations/formateurs/'],
  ])('alias %s → %s', (route, chemin) => {
    rendre(route)
    expect(fenetre().dataset.chemin).toBe(chemin)
  })

  it('aucune iframe ni barre latérale SYGET indépendante', () => {
    const { container } = rendre('/syget/formations')
    expect(container.querySelector('iframe')).toBeNull()
    expect(container.querySelector('aside')).toBeNull()
    expect(screen.queryByRole('navigation', { name: 'Navigation SYGET' })).toBeNull()
  })

  it('paramétrage : fenêtre COMPLETE sans ancre ni pills de sous-vues (captures de référence)', () => {
    rendre('/syget/parametrage')
    expect(fenetre().dataset.chemin).toBe('/syget-app/parametrage/')
    expect(screen.queryAllByRole('tab')).toHaveLength(0)
    expect(screen.queryByText(/Fenêtre SYGET —/)).toBeNull()
  })

  it('navigation interne du fragment → historique ?chemin= (arrière/avant)', async () => {
    rendre('/syget/formations')
    fireEvent.click(screen.getByRole('button', { name: 'simuler-navigation-interne' }))
    await waitFor(() => expect(fenetre().dataset.chemin).toBe('/syget-app/formations/3/'))
  })

  it('changer de sous-vue purge le chemin de navigation interne', async () => {
    rendre('/syget/auditeurs?chemin=%2Fsyget-app%2Fauditeurs%2F1%2Fupdate%2F')
    expect(fenetre().dataset.chemin).toBe('/syget-app/auditeurs/1/update/')
    fireEvent.click(screen.getByRole('tab', { name: 'Importer des étudiants' }))
    await waitFor(() => expect(fenetre().dataset.chemin).toBe('/syget-app/auditeurs/import/'))
  })

  it('formations → groupes : sélecteur natif + fragment de la formation choisie', async () => {
    sygetApi.getFormations.mockResolvedValue([
      { id: 1, intitule: 'Licence STAPS L1' },
      { id: 2, intitule: 'Master APS' },
    ])
    rendre('/syget/formations?sous=groupes')
    await screen.findByRole('button', { name: 'Master APS' })
    expect(fenetre().dataset.chemin).toBe('/syget-app/groupes/formation/1/')
    fireEvent.click(screen.getByRole('button', { name: 'Master APS' }))
    await waitFor(() => expect(fenetre().dataset.chemin).toBe('/syget-app/groupes/formation/2/'))
  })

  it('administration : fragment + panneaux natifs + admin Django en onglet dédié', async () => {
    rendre('/syget/administration')
    expect(fenetre().dataset.chemin).toBe('/syget-app/admin/')
    expect(await screen.findByText('Séances SYGET publiées, reçues par INJS LMD')).toBeTruthy()
    expect(await screen.findByText('Événements SYGET en attente de consommation Présences QR')).toBeTruthy()
    const onglet = screen.getByRole('link', { name: /Admin Django \(onglet\)/ })
    expect(onglet.getAttribute('href')).toBe('/syget-app/admin/?injs_user=admin')
    expect(onglet.getAttribute('target')).toBe('_blank')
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
    expect(
      MODULES_SYGET.flatMap((m) => m.sousVues)
        .filter((s) => s.type === 'fenetre')
        .every((s) => s.chemin.startsWith('/syget-app/')),
    ).toBe(true)
  })

  describe('barre de retour des fenêtres SYGET (demande utilisateur)', () => {
    it('tous modules : lien « Hub SYGET » pour revenir au hub', () => {
      rendre('/syget/formations')
      const lien = screen.getByRole('link', { name: /Hub SYGET/ })
      expect(lien.getAttribute('href')).toBe('/syget')
    })

    it('à l’entrée du module : pas de bouton « Retour au menu » redondant', () => {
      rendre('/syget/formations')
      expect(screen.queryByRole('button', { name: /Retour au menu/ })).toBeNull()
    })

    it('navigation interne : « Retour au menu Formations » apparaît et réinitialise la fenêtre', async () => {
      rendre('/syget/formations')
      fireEvent.click(screen.getByRole('button', { name: 'simuler-navigation-interne' }))
      await waitFor(() => expect(fenetre().dataset.chemin).toBe('/syget-app/formations/3/'))
      const retour = screen.getByRole('button', { name: /Retour au menu Formations/ })
      fireEvent.click(retour)
      await waitFor(() => expect(fenetre().dataset.chemin).toBe('/syget-app/formations/'))
      await waitFor(() => expect(screen.queryByRole('button', { name: /Retour au menu/ })).toBeNull())
    })

    it('paramétrage en pas-à-pas : « Retour au menu Paramétrage » revient à la page complète', async () => {
      rendre('/syget/parametrage?chemin=%2Fsyget-app%2Fparametrage%2Ftypes%2F1%2Fupdate%2F')
      expect(fenetre().dataset.chemin).toBe('/syget-app/parametrage/types/1/update/')
      fireEvent.click(screen.getByRole('button', { name: /Retour au menu Paramétrage/ }))
      await waitFor(() => expect(fenetre().dataset.chemin).toBe('/syget-app/parametrage/'))
    })

    it('sélecteur (groupes) : choix porté par ?chemin= et retour au menu opérationnel', async () => {
      sygetApi.getFormations.mockResolvedValue([
        { id: 1, intitule: 'Licence STAPS L1' },
        { id: 2, intitule: 'Master APS' },
      ])
      rendre('/syget/formations?sous=groupes')
      await screen.findByRole('button', { name: 'Master APS' })
      // Navigation interne depuis la page du sélecteur…
      fireEvent.click(screen.getByRole('button', { name: 'simuler-navigation-interne' }))
      await waitFor(() => expect(fenetre().dataset.chemin).toBe('/syget-app/formations/3/'))
      // …« Retour au menu Formations » ramène à la page du sélecteur.
      fireEvent.click(screen.getByRole('button', { name: /Retour au menu Formations/ }))
      await waitFor(() => expect(fenetre().dataset.chemin).toBe('/syget-app/groupes/formation/1/'))
    })
  })

  it('administration : enveloppe api {data,status} réelle → panneaux rendus sans crash', async () => {
    // Régression utilisateur : « t.map is not a function » — le helper api
    // renvoie { data, status } ; commeListe doit extraire le tableau.
    sygetApi.getInteropSeances.mockResolvedValue({
      status: 200,
      data: {
        count: 1,
        seances: [
          {
            seance_uuid: 'uuid-1',
            version: 1,
            statut: 'PUBLIEE',
            etat_pointage: 'AUCUN',
            contexte_academique: { formation: { intitule: 'FAC' }, module: { titre: 'APS' } },
            programmation: { date: '2026-11-02', heure_debut: '08:00', heure_fin: '12:00' },
            enseignant: { nom: 'K', prenom: 'J' },
          },
        ],
      },
    })
    sygetApi.getOutboxEvents.mockResolvedValue({ status: 200, data: { count: 0, evenements: [] } })
    rendre('/syget/administration')
    expect(await screen.findByText('FAC')).toBeTruthy()
    expect(screen.getByText('File vide : aucun événement en attente.')).toBeTruthy()
  })

  it('sélecteur : enveloppe api {data,status} réelle → pills de formations rendues', async () => {
    sygetApi.getFormations.mockResolvedValue({
      status: 200,
      data: { count: 1, formations: [{ id: 7, intitule: 'Licence ENVELOPPE' }] },
    })
    rendre('/syget/formations?sous=groupes')
    await screen.findByRole('button', { name: 'Licence ENVELOPPE' })
    expect(fenetre().dataset.chemin).toBe('/syget-app/groupes/formation/7/')
  })

  it('ancre d’arrivée inter-hubs : transmise à la fenêtre (#types-formation)', () => {
    rendre('/syget/parametrage#types-formation')
    expect(fenetre().dataset.ancre).toBe('#types-formation')
  })

  it('panneaux natifs : dépublication câblée sur le service', async () => {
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
    rendre('/syget/administration')
    const bouton = await screen.findByRole('button', { name: 'Dépublier' })
    fireEvent.click(bouton)
    await waitFor(() => expect(sygetApi.depublierSeance).toHaveBeenCalledWith('uuid-seance-1', 'motif test'))
    vi.unstubAllGlobals()
  })
})
