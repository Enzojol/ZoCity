// Titre, description et données structurées de la page, écrits au build à partir de IDENTITY, CONTACT et PROJECTS :
// un seul endroit à changer quand le titre ou le texte d'accroche évolue.
import { asset } from '../base'
import { CONTACT, IDENTITY, PROJECTS } from '../data/content'

const esc = (s: string) => s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;')

const SITE_URL = 'https://enzojolivet.com/'
const IMAGE_URL = `https://enzojolivet.com${asset('/og-image.jpg')}`

const title = `ZoCity, une ville miniature en 3D — ${IDENTITY.name}`
const description = `Le portfolio précédent d’${IDENTITY.name} : une ville miniature au crépuscule, où chaque bâtiment ouvre une section.`

const jsonLd = {
  '@context': 'https://schema.org',
  '@type': 'Person',
  name: IDENTITY.name,
  jobTitle: `${IDENTITY.role} — ${IDENTITY.specialty}`,
  url: SITE_URL,
  knowsAbout: IDENTITY.knowsAbout,
  image: IMAGE_URL,
  sameAs: [CONTACT.github, CONTACT.linkedin],
}

/** Remplace les repères `<!--seo-…-->` de index.html ; échoue si un repère reste, ou si le titre ou les données structurées manquent. */
export function seoHead(html: string) {
  const out = html
    .replace('<!--seo-title-->', `<title>${esc(title)}</title>`)
    .replace('<!--seo-description-->', `<meta name="description" content="${esc(description)}" />`)
    .replace('<!--seo-og-title-->', `<meta property="og:title" content="${esc(title)}" />`)
    .replace('<!--seo-twitter-title-->', `<meta name="twitter:title" content="${esc(title)}" />`)
    .replace('<!--seo-json-ld-->', `<script type="application/ld+json">\n${JSON.stringify(jsonLd, null, 2).replace(/</g, '\\u003c')}\n    </script>`)
  const problems = [
    ...(out.match(/<!--seo-[\w-]*-->/g) ?? []).map((m) => `repère ${m} resté dans le HTML`),
    ...(out.includes('<title>') ? [] : ['balise <title> absente']),
    ...(out.includes('type="application/ld+json"') ? [] : ['bloc ld+json absent']),
  ]
  if (problems.length) throw new Error(`index.html : ${problems.join(', ')}`)
  return out
}

/** Échoue le build si un lien de projet (GitHub, étude de cas) manque dans le HTML statique. */
export function assertProjectLinks(html: string) {
  const missing = PROJECTS.flatMap((p) => [p.github, p.evidence, p.caseStudy].filter((u): u is string => !!u).map((url) => ({ slug: p.slug, url }))).filter(
    ({ url }) => !html.includes(`href="${esc(url)}"`),
  )
  if (missing.length) throw new Error(`Liens de projet absents du HTML statique : ${missing.map((m) => `${m.slug} → ${m.url}`).join(', ')}`)
}
