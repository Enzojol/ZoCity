import { defineConfig } from 'vitest/config'
import { fileURLToPath } from 'node:url'

// Les tests portent sur les modules sans rendu (registre des lieux, plan, rues, contenu) : environnement node.
export default defineConfig({
  resolve: { alias: { '@': fileURLToPath(new URL('./src', import.meta.url)) } },
  test: { environment: 'node', include: ['src/**/*.test.ts'] },
})
