// Intégration native A2 : la section SYGET du menu institutionnel porte les
// 7 modules exacts de SYGET-INJS + les sous-menus réels issus du code
// epdtinjs (chevauchements/audit, imports Excel, livrables) — rien d'inventé,
// chaque chemin pointe une route hub existante (App.jsx).
import { describe, it, expect } from 'vitest'
import { ARBORESCENCE } from './arborescence'

const ROUTES_HUB_SYGET = [
  '/syget',
  '/syget/formations',
  '/syget/auditeurs',
  '/syget/formateurs',
  '/syget/parametrage',
  '/syget/simulation',
  '/syget/administration',
  '/syget/livrables',
]

describe('arborescence — section SYGET (module natif A2)', () => {
  const section = ARBORESCENCE.find((s) => s.id === 'syget')

  it('existe au niveau institutionnel, comme Présences QR et Scolarité', () => {
    expect(section).toBeTruthy()
    const ids = ARBORESCENCE.map((s) => s.id)
    expect(ids).toContain('presences_qr')
    expect(ids).toContain('scolarite')
  })

  it('couvre les 7 modules SYGET + chevauchements/audit + imports + livrables', () => {
    const entrees = section.enfants.map((e) => e.id)
    expect(entrees).toEqual([
      'syget.accueil',
      'syget.formations',
      'syget.chevauchements',
      'syget.auditeurs',
      'syget.auditeurs.import',
      'syget.formateurs',
      'syget.formateurs.import',
      'syget.parametrage',
      'syget.simulation',
      'syget.administration',
      'syget.livrables',
    ])
  })

  it('chaque entrée pointe une route hub réelle (aucun chemin inventé)', () => {
    for (const e of section.enfants) {
      const chemin = e.chemin.split('?')[0]
      expect(ROUTES_HUB_SYGET, `chemin ${e.chemin}`).toContain(chemin)
    }
  })

  it('les sous-vues profondes passent par ?sous= (garde-fou orthographe)', () => {
    const profonds = section.enfants.filter((e) => e.chemin.includes('?sous='))
    expect(profonds.map((e) => e.chemin)).toEqual([
      '/syget/formations?sous=chevauchements',
      '/syget/auditeurs?sous=import',
      '/syget/formateurs?sous=import',
    ])
  })

  it('chaque entrée porte des droits (CURP + legacy) comme les autres hubs', () => {
    for (const e of section.enfants) {
      expect(e.droit?.curp?.length, e.id).toBeGreaterThan(0)
      expect(e.droit?.legacy, e.id).toBeTruthy()
    }
  })
})
