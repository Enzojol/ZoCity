// Une canette dont le son n'a pas pu se charger le redemande au clic suivant.
import { afterEach, describe, expect, it, vi } from 'vitest'
import { Noeud, contexte, module_, navigateur } from './faux-dom'

// Le rendu n'entre pas dans ce test : tout ce que la scène demande à three répond par un objet creux.
vi.mock('../../portfolio/lib/three.module.min.js', () => {
  const creux = (): unknown =>
    new Proxy(function () {}, { get: (_, n) => (n === 'then' ? undefined : creux()), apply: creux, construct: () => creux() as object })
  const noms =
    'WebGLRenderer NeutralToneMapping PCFSoftShadowMap Scene OrthographicCamera Mesh BoxGeometry MeshBasicMaterial Color DoubleSide PMREMGenerator HemisphereLight DirectionalLight PlaneGeometry MeshStandardMaterial TextureLoader SRGBColorSpace CanvasTexture RepeatWrapping MeshPhysicalMaterial Vector2 Group'
  return Object.fromEntries(noms.split(' ').map((n) => [n, creux()]))
})
vi.mock('../../portfolio/demos/canstack-canette.js', () => ({ maillage: () => ({}) }))

afterEach(() => {
  vi.unstubAllGlobals()
  vi.restoreAllMocks()
})

describe('les canettes sonores de Canstack', () => {
  it('rejoue le téléchargement après un échec', async () => {
    let joues = 0
    const fenetre = navigateur()
    Object.assign(fenetre, {
      AudioContext: class {
        destination = {}
        currentTime = 0
        resume() {}
        close() {}
        decodeAudioData() {
          return Promise.resolve({})
        }
        createBufferSource() {
          return { connect() {}, start: () => void joues++, stop() {} }
        }
      },
    })
    const dessin = () => ({ createImageData: (l: number, h: number) => ({ data: new Uint8ClampedArray(l * h * 4) }), putImageData() {} })
    vi.stubGlobal('document', {
      createElement: () => Object.assign(new Noeud(), { contexte: dessin }),
      fonts: { load: () => new Promise(() => {}) },
    })
    vi.stubGlobal('requestAnimationFrame', () => 1)
    vi.stubGlobal('cancelAnimationFrame', () => {})
    let coupe = true
    vi.stubGlobal('fetch', () => (coupe ? Promise.reject(new TypeError('Failed to fetch')) : Promise.resolve({ arrayBuffer: () => new ArrayBuffer(8) })))

    const el = new Noeud()
    el.listes['button'] = Array.from({ length: 6 }, () => new Noeud())
    el.querySelector('canvas').contexte = contexte
    const { monter } = await module_('demos/canstack-sons.js')
    monter(el)
    const cliquer = async () => {
      el.listes['button'][0].emettre('click')
      await new Promise((ok) => setImmediate(ok))
    }

    await cliquer()
    expect(joues).toBe(0)
    coupe = false
    await cliquer()
    expect(joues).toBe(1)
  })
})
