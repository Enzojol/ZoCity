// Le portfolio est fait de modules sans build : ce faux navigateur, réduit à ce qu'ils appellent, les déroule sous node.
import { vi } from 'vitest'

type Evenement = Record<string, unknown>
type Ecouteur = (e: Evenement) => unknown

export class Noeud {
  textContent = ''
  innerHTML = ''
  className = ''
  hidden = false
  disabled = false
  width = 0
  height = 0
  clientWidth = 0
  clientHeight = 0
  offsetWidth = 0
  offsetHeight = 0
  offsetTop = 0
  offsetLeft = 0
  dataset: Record<string, string> = {}
  attributs: Record<string, string> = {}
  style: Record<string, unknown> = { setProperty: () => {} }
  children: Noeud[] = []
  listes: Record<string, Noeud[]> = {}
  contexte: (type: string) => unknown = () => null
  ancetre: Noeud | null = null
  private parties: Record<string, Noeud> = {}
  private ecouteurs: Record<string, Set<Ecouteur>> = {}
  private classes = new Set<string>()

  classList = {
    add: (...c: string[]) => c.forEach((n) => this.classes.add(n)),
    remove: (...c: string[]) => c.forEach((n) => this.classes.delete(n)),
    contains: (c: string) => this.classes.has(c),
    toggle: (c: string, oui = !this.classes.has(c)) => {
      if (oui) this.classes.add(c)
      else this.classes.delete(c)
      return oui
    },
  }

  addEventListener(type: string, f: Ecouteur, o: { signal?: AbortSignal } = {}) {
    const liste = (this.ecouteurs[type] ??= new Set())
    liste.add(f)
    o.signal?.addEventListener('abort', () => liste.delete(f))
  }
  removeEventListener(type: string, f: Ecouteur) {
    this.ecouteurs[type]?.delete(f)
  }
  emettre(type: string, e: Evenement = {}) {
    for (const f of [...(this.ecouteurs[type] ?? [])]) f({ preventDefault: () => {}, ...e })
  }
  /** Un navigateur n'envoie pas de clic à un bouton désactivé. */
  cliquer(bouton: Noeud) {
    if (!bouton.disabled) this.emettre('click', { target: bouton })
  }

  querySelector(s: string) {
    return (this.parties[s] ??= new Noeud())
  }
  querySelectorAll(s: string) {
    return this.listes[s] ?? []
  }
  get firstElementChild() {
    return this.querySelector(':first-child')
  }
  get lastElementChild() {
    return this.querySelector(':last-child')
  }
  closest(s: string): Noeud | null {
    return s.includes('button') ? this : this.ancetre
  }
  contains() {
    return false
  }
  getContext(type: string) {
    return this.contexte(type)
  }
  getBoundingClientRect() {
    const { clientWidth: width, clientHeight: height } = this
    return { left: 0, top: 0, right: width, bottom: height, width, height }
  }
  setAttribute(n: string, v: string) {
    this.attributs[n] = String(v)
  }
  insertAdjacentHTML() {}
  append(n: Noeud) {
    this.children.push(n)
  }
  remove() {}
  replaceChildren() {}
  setPointerCapture() {}
  focus() {}
}

/** Contexte 2D ou WebGL dont chaque appel réussit sans rien faire. */
export const contexte = () => new Proxy({}, { get: () => () => contexte2 })
const contexte2 = {}

/** Les images d'animation et l'heure, avancées à la main. Les erreurs levées pendant une image sont gardées. */
export function horloge() {
  let t = 1000
  const file: ((t: number) => void)[] = []
  const erreurs: unknown[] = []
  vi.spyOn(performance, 'now').mockImplementation(() => t)
  vi.stubGlobal('requestAnimationFrame', (f: (t: number) => void) => file.push(f))
  vi.stubGlobal('cancelAnimationFrame', () => {})
  const attendre = () => new Promise((ok) => setImmediate(ok))
  const derouler = async (ms: number) => {
    await attendre()
    for (const fin = t + ms; t < fin; ) {
      t += 40
      for (const f of file.splice(0)) {
        try {
          f(t)
        } catch (e) {
          erreurs.push(e)
        }
      }
      await attendre()
    }
  }
  return { derouler, erreurs }
}

/** Globales communes aux démonstrations. */
export function navigateur() {
  const fenetre = new Noeud()
  vi.stubGlobal('window', fenetre)
  vi.stubGlobal('devicePixelRatio', 1)
  vi.stubGlobal(
    'ResizeObserver',
    class {
      observe() {}
      disconnect() {}
    },
  )
  vi.stubGlobal(
    'MutationObserver',
    class {
      observe() {}
      disconnect() {}
    },
  )
  return fenetre
}

/** Charge un module du portfolio, qui n'a pas de types. */
export const module_ = (chemin: string) => import(/* @vite-ignore */ new URL(`../../portfolio/${chemin}`, import.meta.url).pathname)
