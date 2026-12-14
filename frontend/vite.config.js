import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'

const spaRoutes = new Set(['/login', '/register', '/home', '/students', '/teachers'])

const spaRouteFallback = {
  name: 'spa-route-fallback',
  configureServer(server) {
    server.middlewares.use((req, _res, next) => {
      const url = new URL(req.url, 'http://localhost')
      if (spaRoutes.has(url.pathname)) {
        req.url = `/index.html${url.search}`
      }
      next()
    })
  }
}

export default defineConfig({
  plugins: [vue(), spaRouteFallback]
})
