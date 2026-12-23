// Prépare le site publié sur enzojolivet.com dans dist-portfolio/ : le dossier portfolio/ sans ses scripts de fabrication,
// les fichiers communs de public/, le plan du site, la redirection de l'ancienne page de Gymzo et, sous zocity/, la ville
// construite dans dist/. À lancer après `npm run build`.
import { execSync } from 'node:child_process'
import { createHash } from 'node:crypto'
import { copyFileSync, cpSync, existsSync, mkdirSync, readFileSync, readdirSync, rmSync, statSync, writeFileSync } from 'node:fs'
import { dirname, extname, join, relative } from 'node:path'
import { fileURLToPath } from 'node:url'

const ROOT = fileURLToPath(new URL('..', import.meta.url))
const SOURCE = join(ROOT, 'portfolio')
const CITY = join(ROOT, 'dist')
const OUT = join(ROOT, 'dist-portfolio')
const SITE_URL = 'https://enzojolivet.com/'

/** Reste dans le dépôt sans être servi. */
const NOT_SERVED = new Set(['scenes', 'README.md'])
/** Repris de public/ et servis à la racine. */
const SHARED = ['CNAME', 'cv-enzo-jolivet.pdf', 'favicon.svg', 'robots.txt']
/** La ville n'emporte ni ce qui est déjà à la racine, ni l'ancienne page de Gymzo : seulement sa vignette. */
const inCity = (path) => !['CNAME', 'cv-enzo-jolivet.pdf', 'robots.txt'].includes(path) && !/^gymzo\/(?!cover\.jpg$)/.test(path)
/** Tout autre type de fichier dans le site publié est une erreur. */
const SERVED_TYPES = new Set(['', '.bin', '.css', '.glb', '.html', '.jpg', '.js', '.json', '.m4a', '.pdf', '.svg', '.txt', '.webp', '.woff2', '.xml'])

const git = (args, fallback) => {
  try {
    return execSync(`git ${args}`, { cwd: ROOT, stdio: ['ignore', 'pipe', 'ignore'] }).toString().trim() || fallback
  } catch {
    return fallback
  }
}
const sha = process.env.GITHUB_SHA?.slice(0, 7) ?? git('rev-parse --short=7 HEAD', 'dev')
const lastmod = git('log -1 --format=%cs', new Date().toISOString().slice(0, 10))

if (!existsSync(join(CITY, 'index.html'))) {
  console.error("build-portfolio : la ville n'est pas construite. Lancer npm run build d'abord.")
  process.exit(1)
}

rmSync(OUT, { recursive: true, force: true })
cpSync(SOURCE, OUT, {
  recursive: true,
  filter: (path) => !NOT_SERVED.has(relative(SOURCE, path)) && !path.endsWith('.DS_Store'),
})
cpSync(CITY, join(OUT, 'zocity'), { recursive: true, filter: (path) => inCity(relative(CITY, path)) && !path.endsWith('.DS_Store') })
for (const file of SHARED) copyFileSync(join(ROOT, 'public', file), join(OUT, file))

// Les navigateurs gardent scripts et styles plusieurs heures, mais redemandent toujours la page. Elle donne donc à chacun
// une adresse qui change avec son contenu : directement pour ses propres liens, par une carte d'import pour les autres.
const versions = {}
for (const dir of ['js', 'demos', 'affiches', 'lib', '.']) {
  for (const file of readdirSync(join(OUT, dir), { recursive: dir !== '.' })) {
    const path = join(dir, file)
    if (!['.js', '.css'].includes(extname(path))) continue
    let text = readFileSync(join(OUT, path), 'utf8')
    // Une série importe la feuille de sa démonstration, déjà passée
    if (dir === 'affiches' && extname(path) === '.css') {
      text = text.replace(/@import url\(\.\.\/(demos\/[\w-]+\.css)\)/g, (_, sheet) => `@import url(.${versions[`./${sheet}`]})`)
      writeFileSync(join(OUT, path), text)
    }
    const hash = createHash('sha256').update(text).digest('hex').slice(0, 8)
    versions[`./${path}`] = `./${path}?v=${hash}`
  }
}
const index = join(OUT, 'index.html')
const html = readFileSync(index, 'utf8').replace(/\b(href|src)="([\w/-]+\.(?:js|css))"/g, (_, attribute, path) => `${attribute}="${versions[`./${path}`] ?? path}"`)
if (!html.includes('</title>')) throw new Error('portfolio/index.html : </title> absent')
writeFileSync(
  index,
  html.replace('</title>', `</title>\n<meta name="build" content="${sha}">\n<script type="importmap">${JSON.stringify({ imports: versions })}</script>`),
)

writeFileSync(
  join(OUT, 'sitemap.xml'),
  `<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
  <url>
    <loc>${SITE_URL}</loc>
    <lastmod>${lastmod}</lastmod>
  </url>
</urlset>
`,
)

mkdirSync(join(OUT, 'gymzo'))
writeFileSync(
  join(OUT, 'gymzo', 'index.html'),
  `<!DOCTYPE html>
<html lang="fr"><head><meta charset="utf-8"><title>Gymzo, Enzo Jolivet</title>
<link rel="canonical" href="${SITE_URL}">
<meta http-equiv="refresh" content="0; url=/#gymzo">
<meta name="viewport" content="width=device-width,initial-scale=1">
</head><body><p><a href="/#gymzo">Voir Gymzo</a></p></body></html>
`,
)

const files = readdirSync(OUT, { recursive: true }).filter((f) => statSync(join(OUT, f)).isFile())
const problems = files.filter((f) => !SERVED_TYPES.has(extname(f))).map((f) => `${f} : type de fichier inattendu`)

// Chaque adresse écrite en clair dans le HTML, le CSS et les modules doit mener à un fichier servi. Vite répond des modules de la ville.
const LINKS = {
  '.html': /\b(?:href|src)="([^"#]+)"/g,
  '.css': /url\(\s*["']?([^"')]+?)["']?\s*\)/g,
  '.js': /(?:\bfrom\s*|\bimport\s*\(?\s*|new URL\(\s*)["']([^"']+)["']/g,
}
for (const file of files) {
  const pattern = LINKS[extname(file)]
  if (!pattern || (file.startsWith('zocity/') && extname(file) === '.js')) continue
  const text = readFileSync(join(OUT, file), 'utf8').replace(/\/\*[\s\S]*?\*\//g, '')
  for (const [, link] of text.matchAll(pattern)) {
    if (/^(?:[a-z]+:|\/\/|#)/i.test(link) || (extname(file) === '.js' && !/^[./]/.test(link))) continue
    const path = decodeURIComponent(link.replace(/[?#].*$/, ''))
    const target = path.startsWith('/') ? join(OUT, path) : join(OUT, dirname(file), path)
    if (!existsSync(target)) problems.push(`${file} : ${link} introuvable`)
  }
}
if (problems.length) {
  console.error(`build-portfolio :\n  ${problems.join('\n  ')}`)
  process.exit(1)
}

const bytes = files.reduce((sum, f) => sum + statSync(join(OUT, f)).size, 0)
console.log(`dist-portfolio : ${files.length} fichiers, ${(bytes / 1_000_000).toFixed(1)} Mo, version ${sha}`)
