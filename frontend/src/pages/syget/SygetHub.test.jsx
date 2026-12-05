/**
 * Hub SYGET hybride — alignement sur les 7 modules exacts de SYGET-INJS.
 *
 * Trois familles de sous-vues sont verrouillées :
 * 1. **fenêtres réelles** : iframe proxyfiée `/syget-app/…` en SSO (`injs_user`),
 *    ancre d'onglet placée après la query (`?injs_user=…#pane-…`) ;
 * 2. **panneaux natifs INJS LMD** : registre Interop (dépublication) et file
 *    Outbox Présences QR (acquittement), servis par `/api/interop/*` ;
 * 3. **sélecteurs natifs + fenêtre** pour les pages SYGET contextuelles
 *    (groupes d'une formation, planning d'un groupe).
 *
 * Le menu (arborescence) et le hub doivent décrire exactement les 7 modules.
 */
import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router-dom'
import { ARBORESCENCE } from '@/menu/arborescence'
import SygetHub, { MODULES_SYGET } from './SygetHub'
import sygetApi from '@/services/syget'

vi.mock('@/context/AuthContext', () => ({
  useAuth: () => ({ user: { username: 'agent.demo' } }),
}))

const { SEANCE_REGISTRE, EVENEMENT_OUTBOX } = vi.hoisted(() => {
  const seance = {
    seance_uuid: '11111111-2222-4333-8444-555555555555',
    version: 2,
    statut: 'PUBLIEE',
    etat_pointage: 'OUVERTE_EN_COURS',
    contexte_academique: {
      formation: { intitule: 'Formation Continue des Cadres Sportifs' },
      module: { titre: 'Physiologie de l’Effort' },
    },
    programmation: { date: '2026-12-10', heure_debut: '08:00', heure_fin: '12:00' },
    enseignant: { nom: 'KOUASSI', prenom: 'Jean-Claude' },
  }
  return {
    SEANCE_REGISTRE: seance,
    EVENEMENT_OUTBOX: {
      event_uuid: 'aaaaaaaa-bbbb-4ccc-8ddd-eeeeeeeeeeee',
      registre_uuid: seance.seance_uuid,
      event_type: 'SEANCE_PUBLIEE',
      seance_version: 2,
      statut_livraison: 'DELIVERED',
      tentatives: 1,
      consomme_par_pull: false,
      created_at: '2026-12-05T10:00:00Z',
    },
  }
})

vi.mock('@/services/syget', () => {
  const api = {
    getFormations: vi.fn(),
    getGroupes: vi.fn(),
    getInteropSeances: vi.fn(),
    depublierSeance: vi.fn(),
    getOutboxEvents: vi.fn(),
    acquitterEvent: vi.fn(),
  }
  return { default: api, sygetApi: api }
})

function rendre(chemin) {
  return render(
    <MemoryRouter initialEntries={[chemin]}>
      <SygetHub />
    </MemoryRouter>,
  )
}

const srcIframe = (container) => container.querySelector('iframe')?.getAttribute('src')

// `restoreMocks: true` (vitest.config.js) efface les implémentations après
// chaque test : on les repose ici, avant chaque test.
beforeEach(() => {
  sygetApi.getFormations.mockResolvedValue([{ id: 7, intitule: 'Formation Continue' }])
  sygetApi.getGroupes.mockResolvedValue([
    { id: 3, nom: 'A3_GROUPE1', formation_intitule: 'Formation Continue' },
    { id: 4, nom: 'A4_GROUPE1', formation_intitule: 'Formation Continue' },
  ])
  sygetApi.getInteropSeances.mockResolvedValue({ count: 1, seances: [SEANCE_REGISTRE] })
  sygetApi.depublierSeance.mockResolvedValue({})
  sygetApi.getOutboxEvents.mockResolvedValue({ count: 1, evenements: [EVENEMENT_OUTBOX] })
  sygetApi.acquitterEvent.mockResolvedValue({})
})

describe('les 7 modules exacts de SYGET-INJS', () => {
  it('expose Accueil, Formations, Auditeurs, Formateurs, Paramétrage, Simulation, Administration', () => {
    expect(MODULES_SYGET.map((m) => m.libelle)).toEqual([
      'Accueil', 'Formations', 'Auditeurs', 'Formateurs', 'Paramétrage', 'Simulation', 'Administration',
    ])
  })

  it('le menu latéral décrit exactement ces 7 modules', () => {
    const section = ARBORESCENCE.find((s) => s.id === 'syget')
    expect(section.enfants.map((e) => e.libelle)).toEqual(MODULES_SYGET.map((m) => m.libelle))
    expect(section.enfants.map((e) => e.chemin)).toEqual([
      '/syget', '/syget/formations', '/syget/auditeurs', '/syget/formateurs',
      '/syget/parametrage', '/syget/simulation', '/syget/administration',
    ])
  })

  it.each(MODULES_SYGET.map((m) => [m.id, m.libelle]))(
    'la route du module « %s » ouvre le module dans le hub',
    (id, libelle) => {
      const { container } = rendre(`/syget/${id === 'accueil' ? '' : id}`)
      const barre = container.querySelector('[role="tablist"]')
      expect(within(barre).getByText(libelle)).toBeTruthy()
    },
  )

  it('accepte les chemins historiques renommés (etudiants, enseignants)', () => {
    const alias = { '/syget/etudiants': 'Auditeurs', '/syget/enseignants': 'Formateurs' }
    for (const [chemin, libelle] of Object.entries(alias)) {
      const barre = rendre(chemin).container.querySelector('[role="tablist"]')
      expect(within(barre).getByText(libelle), chemin).toBeTruthy()
    }
  })
})

describe('sous-vues « fenêtre SYGET réelle »', () => {
  const fenetres = MODULES_SYGET.flatMap((m) =>
    m.sousVues.filter((s) => s.type === 'fenetre').map((s) => [m.id, s]),
  )

  it.each(fenetres.map(([mid, s]) => [`${mid}/${s.id}`, s]))(
    'la sous-vue %s embarque la page SYGET en SSO',
    (_nom, sousVue) => {
      const { container } = rendre(`/syget/${_nom.split('/')[0]}?sous=${sousVue.id}`)
      const src = srcIframe(container)
      const attendu = `${sousVue.chemin}?injs_user=agent.demo${sousVue.ancre ? `#${sousVue.ancre}` : ''}`
      expect(src).toBe(attendu)
      // Query SSO avant l'ancre : epdtinjs reçoit bien injs_user.
      expect(src).not.toMatch(/#.*\?/)
      expect(src).not.toMatch(/login|logout|accounts/i)
    },
  )

  it('l’onglet Paramétrage demandé active l’ancre correspondante', () => {
    const { container } = rendre('/syget/parametrage?sous=lieux')
    expect(srcIframe(container)).toBe('/syget-app/parametrage/?injs_user=agent.demo#pane-lieux')
  })

  it('la sous-vue par défaut est la première du module', () => {
    const { container } = rendre('/syget/formations')
    expect(srcIframe(container)).toBe('/syget-app/formations/?injs_user=agent.demo')
  })
})

describe('sous-vues « sélecteur natif + fenêtre contextuelle »', () => {
  it('Groupes pédagogiques : liste du registre puis fenêtre du groupe choisi', async () => {
    const { container } = rendre('/syget/formations?sous=groupes')
    expect(await screen.findByRole('button', { name: 'Formation Continue' })).toBeTruthy()
    await waitFor(() =>
      expect(srcIframe(container)).toBe('/syget-app/groupes/formation/7/?injs_user=agent.demo'),
    )
  })

  it('Planning des séances : changer de groupe change la fenêtre', async () => {
    const user = userEvent.setup()
    const { container } = rendre('/syget/formations?sous=planning')
    await screen.findByRole('button', { name: 'A3_GROUPE1 — Formation Continue' })
    await waitFor(() =>
      expect(srcIframe(container)).toBe('/syget-app/seances/groupe/3/?injs_user=agent.demo'),
    )
    await user.click(screen.getByRole('button', { name: 'A4_GROUPE1 — Formation Continue' }))
    await waitFor(() =>
      expect(srcIframe(container)).toBe('/syget-app/seances/groupe/4/?injs_user=agent.demo'),
    )
  })
})

describe('panneaux natifs INJS LMD (Administration)', () => {
  it('Registre Interop : lignes du registre et dépublication', async () => {
    const user = userEvent.setup()
    vi.spyOn(window, 'prompt').mockReturnValue('motif de test')
    rendre('/syget/administration?sous=registre')
    expect(await screen.findByText('Formation Continue des Cadres Sportifs')).toBeTruthy()
    expect(screen.getByText('KOUASSI Jean-Claude')).toBeTruthy()
    expect(screen.getByText('v2')).toBeTruthy()
    await user.click(screen.getByRole('button', { name: 'Dépublier' }))
    await waitFor(() =>
      expect(sygetApi.depublierSeance).toHaveBeenCalledWith(SEANCE_REGISTRE.seance_uuid, 'motif de test'),
    )
  })

  it('File Outbox : événements en attente et acquittement', async () => {
    const user = userEvent.setup()
    rendre('/syget/administration?sous=outbox')
    expect(await screen.findByText('SEANCE_PUBLIEE')).toBeTruthy()
    expect(screen.getByText('DELIVERED')).toBeTruthy()
    await user.click(screen.getByRole('button', { name: 'Acquitter' }))
    await waitFor(() => expect(sygetApi.acquitterEvent).toHaveBeenCalledWith(EVENEMENT_OUTBOX.event_uuid))
  })

  it('Volumétrie : fenêtre SYGET réelle (tableau de bord admin)', () => {
    const { container } = rendre('/syget/administration?sous=volumetrie')
    expect(srcIframe(container)).toBe('/syget-app/admin/?injs_user=agent.demo')
  })
})
