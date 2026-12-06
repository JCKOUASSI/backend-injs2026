// Prototype A1 — hôte React du rendu fragment SYGET (sans iframe).
import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, waitFor, fireEvent } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import FenetreSyget from './FenetreSyget.jsx'

const FRAGMENT = `
<style data-syget-fragment>.syget-fragment .card { border: 1px; }</style>
<div class="syget-fragment">
  <main class="content-wrap"><h1>Planning du groupe</h1>
    <a href="/syget-app/seances/groupe/2/">Groupe 2</a>
    <a href="/syget-app/formations/1/export/">Export Excel</a>
    <form method="post" action="/syget-app/formations/1/edit/">
      <input name="csrfmiddlewaretoken" value="tok-123"/>
      <input name="intitule" value="Licence STAPS"/>
      <button type="submit">Enregistrer</button>
    </form>
  </main>
</div>
<div class="modal fade" id="globalConfirmModal"><div class="modal-dialog"><div class="modal-content"><div class="modal-body">x</div></div></div></div>
<script data-syget-inline>window.__sygetScriptExecuted = (window.__sygetScriptExecuted || 0) + 1;</script>
`

function reponseFragment(html = FRAGMENT, entetes = {}) {
  return {
    ok: true,
    status: 200,
    text: () => Promise.resolve(html),
    headers: { get: (nom) => entetes[nom] ?? null },
  }
}

function rendre(props = {}) {
  return render(
    <MemoryRouter>
      <FenetreSyget chemin="/syget-app/seances/groupe/1/" utilisateur="admin" {...props} />
    </MemoryRouter>,
  )
}

describe('FenetreSyget — injection du fragment Django (prototype A1)', () => {
  beforeEach(() => {
    vi.unstubAllGlobals()
    window.__sygetScriptExecuted = 0
    document.body.innerHTML = ''
  })

  it('demande le fragment avec l’en-tête X-INJS-LMD-FRAGMENT et le SSO', async () => {
    const fetchMock = vi.fn().mockResolvedValue(reponseFragment())
    vi.stubGlobal('fetch', fetchMock)
    rendre()
    await waitFor(() => expect(fetchMock).toHaveBeenCalled())
    const [url, options] = fetchMock.mock.calls[0]
    expect(url).toBe('/syget-app/seances/groupe/1/?injs_user=admin')
    expect(options.headers['X-INJS-LMD-FRAGMENT']).toBe('1')
    expect(options.credentials).toBe('same-origin')
  })

  it('injecte le contenu et exécute les scripts inline en portée isolée', async () => {
    // Les scripts inline sont exécutés via une portée de fonction par
    // injection : effet de bord observable (compteur global) et aucune balise
    // <script> inline résiduelle dans le DOM.
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(reponseFragment()))
    const { container } = rendre()
    await screen.findByRole('heading', { name: 'Planning du groupe' })
    expect(container.querySelector('.syget-fragment')).not.toBeNull()
    expect(container.querySelector('style[data-syget-fragment]')).not.toBeNull()
    expect(window.__sygetScriptExecuted).toBe(1)
    expect(container.querySelector('script[data-syget-inline]')).toBeNull()
    expect(screen.getByTestId('fenetre-syget').dataset.etat).toBe('pret')
  })

  it('ancre : défilement vers la section ciblée après injection', async () => {
    const spy = vi.spyOn(Element.prototype, 'scrollIntoView').mockImplementation(() => {})
    vi.stubGlobal(
      'fetch',
      vi.fn().mockResolvedValue(
        reponseFragment('<div class="syget-fragment"><main><section id="cible">Bloc</section></main></div>'),
      ),
    )
    rendre({ ancre: '#cible' })
    await waitFor(() => expect(spy).toHaveBeenCalled())
    spy.mockRestore()
  })

  it('navigation successive : ré-exécution sans « already been declared »', async () => {
    // Régression du bug utilisateur : la 2e injection ré-exécutait les const
    // en portée globale → SyntaxError « Identifier … has already been declared ».
    const fetchMock = vi.fn().mockResolvedValue(reponseFragment())
    vi.stubGlobal('fetch', fetchMock)
    rendre()
    const lien = await screen.findByRole('link', { name: 'Groupe 2' })
    fireEvent.click(lien)
    await waitFor(() => expect(fetchMock).toHaveBeenCalledTimes(2))
    await waitFor(() => expect(window.__sygetScriptExecuted).toBe(2))
  })

  it('intercepte un lien interne : rechargement de fragment, pas de navigation complète', async () => {
    const fetchMock = vi.fn().mockResolvedValue(reponseFragment())
    vi.stubGlobal('fetch', fetchMock)
    rendre()
    const lien = await screen.findByRole('link', { name: 'Groupe 2' })
    fireEvent.click(lien)
    await waitFor(() => expect(fetchMock).toHaveBeenCalledTimes(2))
    expect(fetchMock.mock.calls[1][0]).toBe('/syget-app/seances/groupe/2/?injs_user=admin')
  })

  it('laisse les liens d’export au gestionnaire blob (pas de rechargement)', async () => {
    const fetchMock = vi.fn().mockResolvedValue(reponseFragment())
    vi.stubGlobal('fetch', fetchMock)
    rendre()
    const exportLien = await screen.findByRole('link', { name: 'Export Excel' })
    fireEvent.click(exportLien)
    expect(fetchMock).toHaveBeenCalledTimes(1)
  })

  it('soumet un formulaire en POST + CSRF et suit la redirection via l’en-tête d’URL effective', async () => {
    const fetchMock = vi
      .fn()
      .mockResolvedValueOnce(reponseFragment())
      .mockResolvedValueOnce(
        reponseFragment('<div class="syget-fragment"><main><h1>Formation modifiée</h1></main></div>', {
          'X-SYGET-Fragment-URL': '/formations/1/',
        }),
      )
    vi.stubGlobal('fetch', fetchMock)
    const onNavigue = vi.fn()
    rendre({ onNavigue })
    const bouton = await screen.findByRole('button', { name: 'Enregistrer' })
    fireEvent.click(bouton)
    await waitFor(() => expect(fetchMock).toHaveBeenCalledTimes(2))
    const [url, options] = fetchMock.mock.calls[1]
    expect(url).toBe('/syget-app/formations/1/edit/?injs_user=admin')
    expect(options.method).toBe('POST')
    expect(options.headers['X-CSRFToken']).toBe('tok-123')
    expect(options.body).toBeInstanceOf(FormData)
    expect(options.body.get('intitule')).toBe('Licence STAPS')
    // 302 suivi côté proxy → URL effective remontée pour l’historique React.
    await waitFor(() => expect(onNavigue).toHaveBeenCalledWith('/formations/1/'))
    await screen.findByRole('heading', { name: 'Formation modifiée' })
  })

  it('erreur réseau : état erreur affiché, pas de crash', async () => {
    vi.stubGlobal('fetch', vi.fn().mockRejectedValue(new Error('boom')))
    rendre()
    await waitFor(() => expect(screen.getByTestId('fenetre-syget').dataset.etat).toBe('erreur'))
    expect(screen.getByRole('alert')).toBeTruthy()
  })
})
