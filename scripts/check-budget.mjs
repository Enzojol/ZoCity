// Budget de poids, à lancer après `npm run build` : échoue si les modèles 3D ou le moteur 3D dépassent leur plafond.
// Mégaoctets décimaux, comme les tailles affichées par Vite. Les plafonds se changent par variables d'environnement (essais).
import { appendFileSync, readdirSync, statSync } from 'node:fs'
import { join } from 'node:path'

const MB = 1_000_000
const limits = {
  models: Number(process.env.BUDGET_MODELS_MB ?? 3) * MB,
  vendor: Number(process.env.BUDGET_VENDOR_MB ?? 1.4) * MB,
}

const size = (file) => statSync(file).size
const models = readdirSync('public/city')
  .filter((f) => f.endsWith('.glb'))
  .reduce((sum, f) => sum + size(join('public/city', f)), 0)

const vendorFiles = readdirSync('dist/assets').filter((f) => /^three-vendor-.*\.js$/.test(f))
if (vendorFiles.length !== 1) {
  console.error(`check-budget: un seul fichier three-vendor attendu dans dist/assets, trouvé ${vendorFiles.length}. Lancer npm run build d'abord.`)
  process.exit(1)
}
const vendor = size(join('dist/assets', vendorFiles[0]))

const rows = [
  ['Modèles 3D (public/city/*.glb)', models, limits.models],
  ['Moteur 3D (three-vendor)', vendor, limits.vendor],
]
const fmt = (n) => `${(n / MB).toFixed(2)} Mo`

let failed = false
const lines = ['| Poste | Taille | Plafond | État |', '| --- | --- | --- | --- |']
for (const [name, value, limit] of rows) {
  const ok = value <= limit
  if (!ok) failed = true
  console.log(`${ok ? 'ok     ' : 'TROP GROS'} ${name} : ${fmt(value)} / ${fmt(limit)}`)
  lines.push(`| ${name} | ${fmt(value)} | ${fmt(limit)} | ${ok ? 'ok' : 'dépassé'} |`)
}

if (process.env.GITHUB_STEP_SUMMARY) appendFileSync(process.env.GITHUB_STEP_SUMMARY, `### Budget de poids\n\n${lines.join('\n')}\n`)
if (failed) process.exit(1)
