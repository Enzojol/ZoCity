// Une feuille de style qui n'arrive pas est redemandée à la prochaine ouverture du projet.
import { createRequire } from 'node:module'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { Noeud, navigateur } from './faux-dom'

type Feuille = { href: string; onload: () => void; onerror: () => void; retiree: boolean }

afterEach(() => {
  vi.unstubAllGlobals()
  vi.restoreAllMocks()
})

function ouvrir() {
  navigateur()
  vi.stubGlobal(
    'IntersectionObserver',
    class {
      observe() {}
      disconnect() {}
    },
  )
  const feuilles: Feuille[] = []
  vi.stubGlobal('document', {
    createElement: () => {
      const l = { retiree: false, remove: () => void (l.retiree = true) }
      return l
    },
    head: { append: (l: Feuille) => feuilles.push(l) },
  })
  // page.js emploie import.meta.resolve, que vitest ne sait pas servir : node charge ce module lui-même
  const { animer } = createRequire(import.meta.url)('../../portfolio/js/page.js')
  /** Ouvre le projet ; la promesse tient quand sa série est montée. */
  const projet = (charge: () => void) => {
    const page = new Noeud()
    const demandees = feuilles.length
    animer(page, { id: 'quizzo', n: 'Quizzo', k: '', etat: '', tech: '', liens: [] }, true)
    return vi.waitFor(() => {
      if (feuilles.length > demandees) charge()
      expect(page.querySelector('.serie').innerHTML).toContain('affiche')
    })
  }
  return { feuilles, projet }
}

describe('la feuille de style d’un projet', () => {
  it('est redemandée après un échec, et une seule fois quand elle est arrivée', async () => {
    const { feuilles, projet } = ouvrir()
    await projet(() => feuilles[feuilles.length - 1].onerror())
    expect(feuilles[0].retiree).toBe(true)
    await projet(() => feuilles[feuilles.length - 1].onload())
    expect(feuilles).toHaveLength(2)
    await projet(() => {})
    expect(feuilles).toHaveLength(2)
  })
})
