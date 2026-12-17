// Le HTML statique porte le titre, la description et les données structurées : un repère oublié ou un bloc manquant doit faire échouer le build.
import { describe, expect, it } from 'vitest'
import { seoHead } from './head'

const MARKERS = ['description', 'title', 'og-title', 'twitter-title', 'json-ld'].map((m) => `<!--seo-${m}-->`).join('\n')

describe('seoHead', () => {
  it('remplace tous les repères et produit titre et données structurées', () => {
    const html = seoHead(`<head>\n${MARKERS}\n</head>`)
    expect(html).not.toContain('<!--seo-')
    expect(html).toContain('<title>')
    expect(html).toContain('application/ld+json')
  })

  it('échoue si un repère inconnu reste dans le HTML', () => {
    expect(() => seoHead(`${MARKERS}\n<!--seo-canonical-->`)).toThrow(/<!--seo-canonical-->/)
  })

  it('échoue si le repère du titre ou celui des données structurées manque', () => {
    expect(() => seoHead(MARKERS.replace('<!--seo-title-->', ''))).toThrow(/<title>/)
    expect(() => seoHead(MARKERS.replace('<!--seo-json-ld-->', ''))).toThrow(/ld\+json/)
  })
})
