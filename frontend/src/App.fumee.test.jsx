// Fumée « arbre complet » : le rendu des routes critiques ne doit JAMAIS
// atteindre le garde-fou ErreurFatale (« L'application n'a pas pu s'afficher »).
// Né de l'incident du 2026-12-05 (crash useContext au chargement de l'aperçu) :
// ce test attrape en jsdom tout crash de rendu des routes '/' , '/syget' et
// '/login', indépendamment du serveur Vite et du cache navigateur.
import { describe, it, expect, vi, beforeEach } from 'vitest'
import React from 'react'
import { render, act } from '@testing-library/react'
import { QueryClientProvider } from '@tanstack/react-query'
import { QueryClient } from '@tanstack/react-query'
import ErreurFatale from './components/ErreurFatale.jsx'

vi.mock('./context/AuthContext', () => ({
  AuthProvider: ({ children }) => children,
  useAuth: () => ({
    user: { role: 'ADMIN', username: 'admin', capabilities: null },
    isAuthenticated: true,
    login: vi.fn(),
    logout: vi.fn(),
    syncCapabilities: vi.fn(),
  }),
}))

const CARTE_CRASH = 'n’a pas pu s’afficher'

function rendreRoute(pathname) {
  window.history.pushState({}, '', pathname)
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } })
  return import('./App').then(({ default: App }) =>
    render(
      <React.StrictMode>
        <ErreurFatale>
          <QueryClientProvider client={client}>
            <App />
          </QueryClientProvider>
        </ErreurFatale>
      </React.StrictMode>,
    ),
  )
}

describe('fumée rendu des routes critiques', () => {
  beforeEach(() => {
    window.history.pushState({}, '', '/')
  })

  it.each(['/', '/syget', '/login'])('rend %s sans carte ErreurFatale', async (pathname) => {
    const utils = await rendreRoute(pathname)
    // Laisse les chunks paresseux (lazy/Suspense) se résoudre : un crash
    // différé dans une page chargée paresseusement doit aussi être vu ici.
    await act(async () => {
      await new Promise((resoudre) => setTimeout(resoudre, 300))
    })
    expect(utils.container.textContent).not.toContain(CARTE_CRASH)
  })
})
