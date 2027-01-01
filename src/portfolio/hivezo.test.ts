// La démonstration Hivezo : le chevalier avance d'un rendez-vous à l'autre, quoi que fasse le visiteur ou la carte graphique.
import { afterEach, describe, expect, it, vi } from 'vitest'
import { Noeud, contexte, horloge, module_, navigateur } from './faux-dom'

async function monter({ webgl = true, manque = '' } = {}) {
  navigateur()
  const temps = horloge()
  vi.stubGlobal('getComputedStyle', () => ({ getPropertyValue: () => '4' }))
  vi.stubGlobal(
    'Image',
    class {
      src = ''
      decode() {
        return manque && this.src.includes(manque) ? Promise.reject(new Error('image absente')) : Promise.resolve()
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
  if (webgl) toile.contexte = contexte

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

  it('ne laisse rien poser sur le chemin du chevalier en marche', async () => {
    const h = await monter()
    h.avancer()
    await h.derouler(4000)
    h.avancer()
    await h.derouler(4000)
    h.avancer()
    await h.derouler(120)
    const visee = h.cases.findIndex((c, i) => i > 2 && c.dataset.etat === 'pose')
    expect(visee).toBeGreaterThan(3)
    for (let i = 3; i < visee; i++) expect(h.cases[i].disabled).toBe(true)
    expect(h.cases[visee + 1].disabled).toBe(false)
    await h.derouler(4000)
    expect(h.cases[visee].dataset.etat).toBe('fait')
  })

  it('avance sur l’image fixe quand le navigateur n’a pas WebGL', async () => {
    const h = await monter({ webgl: false })
    expect(h.el.classList.contains('hv-fixe')).toBe(true)
    h.avancer()
    await h.derouler(200)
    expect(h.cases[1].dataset.etat).toBe('fait')
    h.avancer()
    await h.derouler(200)
    expect(h.cases[2].dataset.etat).toBe('fait')
  })

  it('passe à l’image fixe quand une image du couloir manque', async () => {
    vi.spyOn(console, 'error').mockImplementation(() => {})
    const h = await monter({ manque: 'heros' })
    expect(h.el.classList.contains('hv-fixe')).toBe(true)
    h.avancer()
    await h.derouler(200)
    expect(h.cases[1].dataset.etat).toBe('fait')
  })

  it('termine la marche en cours quand WebGL est perdu', async () => {
    const h = await monter()
    h.avancer()
    await h.derouler(120)
    h.toile.emettre('webglcontextlost')
    await h.derouler(200)
    expect(h.cases[1].dataset.etat).toBe('fait')
    h.avancer()
    await h.derouler(200)
    expect(h.cases[2].dataset.etat).toBe('fait')
  })
})
