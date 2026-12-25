// La démonstration Hivezo : le chevalier avance d'un rendez-vous à l'autre, quoi que fasse le visiteur ou la carte graphique.
import { afterEach, describe, expect, it, vi } from 'vitest'
import { Noeud, contexte, horloge, module_, navigateur } from './faux-dom'

async function monter() {
  navigateur()
  const temps = horloge()
  vi.stubGlobal('getComputedStyle', () => ({ getPropertyValue: () => '4' }))
  vi.stubGlobal(
    'Image',
    class {
      src = ''
      decode() {
        return Promise.resolve()
      }
    },
  )
  vi.stubGlobal('document', { createElement: () => Object.assign(new Noeud(), { contexte }) })

  const el = new Noeud()
  const cases = Array.from({ length: 8 }, (_, i) => Object.assign(new Noeud(), { dataset: { i: String(i) } }))
  el.listes['.hv-cases button'] = cases
  el.listes['.hv-choix button'] = ['reunion', 'repas', 'formation', 'sport'].map((t) => Object.assign(new Noeud(), { dataset: { t } }))
  const jour = el.querySelector('.hv-jour')
  Object.assign(jour, { clientWidth: 1200, clientHeight: 600 })
  const toile = el.querySelector('canvas')
  toile.contexte = contexte

  const { monter } = await module_('demos/hivezo.js')
  monter(el)
  await temps.derouler(200)
  const bouton = el.querySelector('.hv-avancer')
  return {
    el,
    cases,
    toile,
    ...temps,
    avancer: () => el.cliquer(bouton),
    dit: () => el.querySelector('.hv-dit').textContent,
  }
}

afterEach(() => {
  vi.unstubAllGlobals()
  vi.restoreAllMocks()
})

describe('démonstration Hivezo', () => {
  it('garde le rendez-vous vers lequel le chevalier marche', async () => {
    const h = await monter()
    h.avancer()
    await h.derouler(120)
    h.el.cliquer(h.cases[1])
    await h.derouler(4000)
    expect(h.erreurs).toEqual([])
    expect(h.cases[1].dataset.etat).toBe('fait')
    expect(h.dit()).toBe('10 h, Réunion, c’est fait.')
    h.avancer()
    await h.derouler(4000)
    expect(h.cases[2].dataset.etat).toBe('fait')
  })
})
