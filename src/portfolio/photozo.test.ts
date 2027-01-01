// « Faire les trois prises » photographie aux trois places prévues, quoi que fasse la souris pendant la série.
import { afterEach, describe, expect, it, vi } from 'vitest'
import { Noeud, horloge, module_, navigateur } from './faux-dom'

/** La série complète ; `visiteur` agit sur l'album avant chaque pas de 100 ms. Rend les lampes des prises, en pixels. */
async function serie(visiteur: (toile: Noeud, q: (s: string) => Noeud) => void) {
  navigateur()
  const temps = horloge()
  vi.useFakeTimers({ toFake: ['setTimeout', 'clearTimeout'] })
  vi.stubGlobal('matchMedia', () => ({ matches: false }))
  vi.stubGlobal('document', { fonts: { ready: Promise.resolve() } })
  vi.stubGlobal(
    'Image',
    class {
      width = 4
      height = 3
      decode() {
        return Promise.resolve()
      }
    },
  )

  let prises: number[] = []
  const gl = new Proxy(
    {},
    {
      get: (_, nom) =>
        nom === 'getUniformLocation'
          ? (_p: unknown, u: string) => u
          : (lieu: unknown, v: number[]) => {
              if (nom === 'uniform2fv' && lieu === 'uPrise') prises = v
              return {}
            },
    },
  )
  const el = new Noeud()
  Object.assign(el, { clientWidth: 800, clientHeight: 900 })
  el.ancetre = new Noeud()
  const q = (s: string) => el.querySelector(s)
  const toile = Object.assign(q('.ph-gl'), { clientWidth: 800, clientHeight: 900, contexte: () => gl })
  Object.assign(q('.ph-titre'), { offsetTop: 90, offsetHeight: 80 })
  Object.assign(q('.ph-bas'), { offsetTop: 800 })
  const film = Object.assign(q('.ph-film'), { offsetTop: 680, offsetWidth: 700, offsetHeight: 100 })
  film.children = Array.from({ length: 7 }, () => {
    const li = new Noeud()
    Object.assign(li.firstElementChild, { clientWidth: 96, clientHeight: 72, contexte: () => ({ fillRect() {}, drawImage() {} }) })
    return li
  })

  const { monter } = await module_('demos/photozo.js')
  monter(el)
  await temps.derouler(80)
  q('.ph-auto').emettre('click')
  for (let i = 0; i < 20; i++) {
    visiteur(toile, q)
    await vi.advanceTimersByTimeAsync(100)
    await temps.derouler(80)
  }
  expect(temps.erreurs).toEqual([])
  return prises
}

afterEach(() => {
  vi.useRealTimers()
  vi.unstubAllGlobals()
  vi.restoreAllMocks()
})

const souris = { pointerType: 'mouse', clientX: 400, clientY: 450 }

describe('démonstration PhotoZo, les trois prises d’un coup', () => {
  it('ignore la souris qui bouge sur l’album', async () => {
    const seule = await serie(() => {})
    expect(seule).toHaveLength(6)
    expect(await serie((toile) => toile.emettre('pointermove', souris))).toEqual(seule)
  })

  it('ignore les clics sur l’album', async () => {
    const seule = await serie(() => {})
    const cliquee = await serie((toile) => {
      toile.emettre('pointerdown', souris)
      toile.emettre('pointerup', souris)
    })
    expect(cliquee).toEqual(seule)
  })

  it('ne laisse pas photographier entre deux prises', async () => {
    const seule = await serie(() => {})
    const cliquee = await serie((_, q) => q('.ph-prendre').emettre('click'))
    expect(cliquee).toEqual(seule)
  })
})
