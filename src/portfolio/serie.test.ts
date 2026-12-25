// Une démonstration en panne dit pourquoi : une coupure réseau n'est pas une carte graphique absente.
import { afterEach, describe, expect, it, vi } from 'vitest'
import { Noeud, module_, navigateur } from './faux-dom'

const WEBGL = 'Cette démonstration a besoin de WebGL 2, absent de ce navigateur.'
const CHARGEMENT = 'Cette démonstration n’a pas pu se charger. Rechargez la page.'

/** Une série d'une seule démonstration, qui entre aussitôt à l'écran. */
async function panne(charger: () => Promise<unknown>, { webgl2 }: { webgl2: boolean }) {
  navigateur()
  vi.spyOn(console, 'error').mockImplementation(() => {})
  vi.stubGlobal('document', { createElement: () => Object.assign(new Noeud(), { contexte: () => (webgl2 ? {} : null) }) })
  vi.stubGlobal(
    'IntersectionObserver',
    class {
      private suite: (v: unknown[]) => void
      constructor(suite: (v: unknown[]) => void) {
        this.suite = suite
      }
      observe(target: Noeud) {
        this.suite([{ target, isIntersecting: true }])
      }
      disconnect() {}
      unobserve() {}
    },
  )
  let message = ''
  const place = Object.assign(new Noeud(), {
    querySelector: () => null,
    insertAdjacentHTML: (_: string, html: string) => void (message = html.replace(/<[^>]+>/g, '')),
  })
  const el = new Noeud()
  Object.assign(el, { querySelector: () => place })
  const { serie } = await module_('affiches/serie.js')
  serie({ '.demo': charger })(el, { calme: true })
  await vi.waitFor(() => expect(message).not.toBe(''))
  return message
}

afterEach(() => {
  vi.unstubAllGlobals()
  vi.restoreAllMocks()
})

const coupure = () => Promise.reject(new TypeError('Failed to fetch dynamically imported module'))
const sansCarte = () =>
  Promise.resolve({
    monter: () => {
      throw new Error('Error creating WebGL context.')
    },
  })

describe('panne d’une démonstration', () => {
  it.each([true, false])('un module qui ne se télécharge pas est un échec de chargement (WebGL 2 : %s)', async (webgl2) => {
    expect(await panne(coupure, { webgl2 })).toBe(CHARGEMENT)
  })

  it('WebGL 2 absent reste annoncé', async () => {
    expect(await panne(sansCarte, { webgl2: false })).toBe(WEBGL)
  })

  it('un échec signalé par la démonstration elle-même n’accuse pas WebGL 2 quand il est là', async () => {
    const { panne: signaler } = await module_('affiches/serie.js')
    const monter = (place: Noeud) => void signaler(place)
    expect(await panne(() => Promise.resolve({ monter }), { webgl2: true })).toBe(CHARGEMENT)
  })
})
