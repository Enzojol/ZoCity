// Sur les formats à publier, l'affiche part en image : le bouton et la consigne n'y servent à rien. Un écran touché, lui, les garde.
import { readFileSync } from 'node:fs'
import { describe, expect, it } from 'vitest'

const feuilles = ['demos/hivezo.css', 'affiches/hivezo.css']
  .map((f) => readFileSync(new URL(`../../portfolio/${f}`, import.meta.url), 'utf8').replace(/\/\*[\s\S]*?\*\//g, ''))
  .join('\n')

/** Les blocs @media : leur condition et leurs règles. */
const blocs = [...feuilles.matchAll(/@media\s+([^{]+)\{((?:[^{}]*\{[^{}]*\})*)\s*\}/g)].map(([, condition, regles]) => ({ condition, regles }))

function vaut(condition: string, largeur: number, hauteur: number) {
  const mesures: Record<string, number> = { width: largeur, height: hauteur, 'aspect-ratio': largeur / hauteur }
  return condition.split(',').some((alternative) =>
    [...alternative.matchAll(/\((min|max)-(width|height|aspect-ratio):\s*(\d+)(?:px|\/(\d+))?\)/g)].every(([, sens, quoi, a, b]) => {
      const seuil = Number(a) / Number(b ?? 1)
      return sens === 'min' ? mesures[quoi] >= seuil : mesures[quoi] <= seuil
    }),
  )
}

const masque = (cible: string, largeur: number, hauteur: number) =>
  blocs.some((b) => vaut(b.condition, largeur, hauteur) && new RegExp(`\\${cible}(?![\\w-])[^{}]*\\{[^}]*display:\\s*none`).test(b.regles))

describe('Hivezo sur une tablette tenue debout', () => {
  it.each([
    [744, 1133],
    [820, 1180],
    [820, 1106],
    [1024, 1366],
    [1032, 1376],
  ])('%i × %i garde le bouton « Avancer » et la consigne', (l, h) => {
    expect(masque('.hv-avancer', l, h)).toBe(false)
    expect(masque('.hv-geste', l, h)).toBe(false)
  })

  it.each([
    [1080, 1350],
    [1080, 1920],
  ])('l’image à publier en %i × %i reste sans eux', (l, h) => {
    expect(masque('.hv-avancer', l, h)).toBe(true)
    expect(masque('.hv-geste', l, h)).toBe(true)
  })
})

describe('Hivezo sur l’image fixe', () => {
  it('cache le canevas, qu’un contexte WebGL perdu laisserait blanc par-dessus', () => {
    expect(feuilles).toMatch(/\.hv-fixe canvas\s*\{[^}]*visibility:\s*hidden/)
  })
})
