import { defineConfig, type Plugin } from 'vite'
import react from '@vitejs/plugin-react'
import { execSync } from 'node:child_process'
import { readFileSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import { CHOOSE_MODE, STATIC_CSS, staticPage } from './src/static/page'
import { assertProjectLinks, seoHead } from './src/static/head'
import { BASE } from './src/base'

/** Version du paquet et commit du build : GITHUB_SHA en CI, git en local, « dev » sans dépôt. */
const version: string = JSON.parse(readFileSync(new URL('./package.json', import.meta.url), 'utf8')).version
const sha = (() => {
  if (process.env.GITHUB_SHA) return process.env.GITHUB_SHA.slice(0, 7)
  try {
    return execSync('git rev-parse --short=7 HEAD', { stdio: ['ignore', 'pipe', 'ignore'] }).toString().trim()
  } catch {
    return 'dev'
  }
})()
const build = `${version}+${sha}`

/** Écrit la version texte dans le HTML, pour qu'elle existe sans JavaScript. */
function staticVersion(): Plugin {
  return {
    name: 'static-version',
    transformIndexHtml: (source) => {
      const html = seoHead(source)
        .replace('<!--static-style-->', `<style>${STATIC_CSS}</style>`)
        .replace('<!--choose-mode-->', `<script>${CHOOSE_MODE}</script>`)
        .replace('<!--static-page-->', staticPage(build))
      assertProjectLinks(html)
      return { html, tags: [{ tag: 'meta', attrs: { name: 'build', content: build }, injectTo: 'head' }] }
    },
  }
}

export default defineConfig({
  base: BASE,
  plugins: [react(), staticVersion()],
  define: { __BUILD__: JSON.stringify(build) },
  resolve: {
    alias: {
      '@': fileURLToPath(new URL('./src', import.meta.url)),
    },
  },
  build: {
    // Seul three-vendor dépasse 500 kB (1,2 Mo) : c'est le moteur 3D, chargé à la demande. Tout autre fichier qui l'approcherait doit déclencher l'alerte.
    chunkSizeWarningLimit: 1250,
    rollupOptions: {
      output: {
        // Le moteur 3D dans son propre fichier : un changement du code de l'app ne l'invalide plus pour les visiteurs qui reviennent.
        // React et les petits helpers de Vite ont leur fichier : partagés par le point d'entrée et par le moteur, ils seraient
        // sinon avalés par le moteur, et la version texte le téléchargerait avec eux.
        manualChunks: (id) => {
          if (/node_modules\/(react|react-dom|scheduler)\/|vite\/preload-helper|commonjsHelpers/.test(id)) return 'react-vendor'
          if (
            /node_modules\/(three|@react-three|postprocessing|n8ao|three-stdlib|three-mesh-bvh|troika-[^/]+|maath|meshline|camera-controls|detect-gpu|stats-gl|stats\.js|@monogrid|its-fine|tunnel-rat|suspend-react|react-use-measure|@use-gesture)\//.test(id)
          )
            return 'three-vendor'
        },
      },
    },
  },
})
