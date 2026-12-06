import { fileURLToPath, URL } from 'node:url'
import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// Alias partagé entre l'application et les tests (vitest.config.js doit rester aligné).
const alias = { '@': fileURLToPath(new URL('./src', import.meta.url)) }

// https://vitejs.dev/config/
export default defineConfig(({ mode }) => {
  // Aperçu derrière un reverse proxy TLS (ex: https://<port>-<sandbox>.e2b.app) :
  // forcer le WebSocket HMR en WSS. En local simple, on laisse Vite décider.
  const hmr = process.env.VITE_HMR_PROTOCOL
    ? {
        protocol: process.env.VITE_HMR_PROTOCOL,
        clientPort: Number(process.env.VITE_HMR_CLIENT_PORT || 443),
      }
    : undefined

  // Transmet au backend les en-têtes du proxy d'origine (hôte public, proto https)
  // afin que Django génère les bonnes URL absolues et les bons cookies CSRF.
  const forwardHeaders = (proxyReq, req) => {
    const host = req.headers['x-forwarded-host'] || req.headers.host
    // Le proxy de l'aperçu Arena (*.e2b.app) est toujours expose en HTTPS,
    // meme s'il ne propage pas (ou propage mal) X-Forwarded-Proto : on force
    // https des que l'hote public transmis est un hote e2b.app. Un override
    // explicite par variable d'environnement reste possible.
    const protoRecu = req.headers['x-forwarded-proto']
    const hotePublic = String(host || '')
    const forceHttps =
      process.env.VITE_FORCE_HTTPS === '1' || /\.e2b\.app$/i.test(hotePublic)
    const proto = forceHttps ? 'https' : protoRecu || 'http'
    proxyReq.setHeader('X-Forwarded-Host', host || '')
    proxyReq.setHeader('X-Forwarded-Proto', proto)
    proxyReq.setHeader('X-Forwarded-For', req.socket.remoteAddress || '')
  }
  const proxyOpts = {
    target: 'http://127.0.0.1:8000',
    changeOrigin: true,
    configure: (proxy) => {
      proxy.on('proxyReq', forwardHeaders)
    },
  }

  // L'administration Django ne doit jamais transiter par le port 3000, exposé
  // au public via le proxy/le tunnel : elle reste réservée à
  // http://127.0.0.1:8000/admin/. Blocage ciblé sur le segment exact 'admin'
  // uniquement : les routes SPA /administration/… et les fichiers
  // /static/admin/… ne sont pas concernés.
  const blocageAdmin = (server) => {
    server.middlewares.use((req, res, next) => {
      const chemin = decodeURIComponent((req.url || '').split('?')[0])
      if (chemin === '/admin' || chemin.startsWith('/admin/')) {
        res.writeHead(404, { 'Content-Type': 'text/plain; charset=utf-8' })
        res.end('Not Found')
        return
      }
      next()
    })
  }

  return {
    plugins: [
      react(),
      // L'administration Django ne doit jamais transiter par le port 3000,
      // exposé au public via le proxy/le tunnel : elle reste réservée à
      // http://127.0.0.1:8000/admin/. Blocage ciblé sur le segment exact
      // 'admin' uniquement : les routes SPA /administration/… et les fichiers
      // /static/admin/… ne sont pas concernés.
      {
        name: 'injs-blocage-admin',
        // Même blocage sur le serveur de développement ET sur le serveur de
        // prévisualisation (`vite preview`) : sans configurePreviewServer, le
        // repli SPA de preview répondrait 200 sur /admin/ au lieu de 404.
        configureServer: blocageAdmin,
        configurePreviewServer: blocageAdmin,
      },
    ],
    resolve: { alias },
    server: {
      // Ports du projet : l'API Django sur 8000, le front sur 3000 (règle projet).
      port: 3000,
      strictPort: true,
      host: true,
      allowedHosts: ['.e2b.app', '.trycloudflare.com', 'localhost', '127.0.0.1'],
      hmr,
      proxy: {
        // Aligne le frontend sur le backend réellement écouté (127.0.0.1:8000).
        // Les appels via chemin relatif /api contournent aussi les restrictions CORS.
        '/api': proxyOpts,
        // Fichiers servis par le backend. '/admin' n'est volontairement PAS
        // proxifié : voir le plugin injs-blocage-admin ci-dessus.
        '/static': proxyOpts,
        '/media': proxyOpts,
        // Fenêtres SYGET embarquées par le hub : sans ce proxy, le serveur
        // Vite renverrait l'index SPA et chaque iframe réafficherait
        // l'application INJS LMD au lieu d'epdtinjs (bug constaté en aperçu).
        '/syget-app': proxyOpts,
      },
    },
    // Serveur de PRÉVISUALISATION (`vite preview`) : sert le bundle de
    // production sur le même port et avec le même proxy que le serveur de
    // développement. Utile quand le mode développement est perturbé par la
    // passerelle d'aperçu (WebSocket/HMR) : la démonstration reste possible.
    preview: {
      port: 3000,
      strictPort: true,
      host: true,
      allowedHosts: ['.e2b.app', '.trycloudflare.com', 'localhost', '127.0.0.1'],
      proxy: {
        '/api': proxyOpts,
        '/static': proxyOpts,
        '/media': proxyOpts,
        '/syget-app': proxyOpts,
      },
    },
    build: {
      outDir: 'dist',
      sourcemap: mode !== 'production',
      rollupOptions: {
        output: {
          manualChunks(id) {
            if (!id.includes('/node_modules/')) return undefined
            if (/\/node_modules\/(react|react-dom|scheduler)\//.test(id)) return 'vendor-react'
            if (/\/node_modules\/(react-router|react-router-dom)\//.test(id)) return 'vendor-router'
            if (id.includes('/node_modules/@tanstack/')) return 'vendor-query'
            return undefined
          },
        },
      },
    },
  }
})
