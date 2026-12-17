// Garde-fous sur les données de la ville : un lieu ajouté ou déplacé de travers fait échouer ces tests avant de se voir à l'écran.
import { existsSync, readFileSync } from 'node:fs'
import { beforeAll, describe, expect, it, vi } from 'vitest'
import { CONTACT, DEPOT_PROJECTS, INTERESTS, JOBS, PROJECTS, SCHOOLS, SKILLS, SOCIALS } from '@/data/content'

// Les bâtiments et les panneaux sont des composants React : ils ne servent pas ici. Les bâtiments gardent leur nom de fonction,
// c'est lui qui les relie à leur modèle dans buildings.tsx.
vi.mock('./buildings', () => {
  const stub = (name: string) => Object.defineProperty(() => null, 'name', { value: name })
  return Object.fromEntries(['Depot', 'Gym', 'Interests', 'Post', 'School', 'Square', 'Tower', 'Workshop'].map((n) => [n, stub(n)]))
})
vi.mock('@/ui/panels', () => {
  const stub = () => null
  return Object.fromEntries(['ContactPanel', 'ExperiencePanel', 'GymPanel', 'InterestsPanel', 'OpenSourcePanel', 'SchoolPanel', 'SkillsPanel', 'ZoCityPanel'].map((n) => [n, stub]))
})
vi.mock('@react-three/drei', () => ({ useGLTF: Object.assign(() => ({}), { preload: () => {} }) }))
vi.mock('./shaders', () => ({ makeBaked: () => ({}) }))

type Places = typeof import('./places')
type Layout = typeof import('./layout')
type Network = typeof import('./scene/network')
type Models = typeof import('./models')
let places: Places
let layout: Layout
let network: Network
let models: Models

beforeAll(async () => {
  // store.ts lit matchMedia au chargement
  vi.stubGlobal('window', { matchMedia: () => ({ matches: false }) })
  ;[places, layout, network, models] = await Promise.all([import('./places'), import('./layout'), import('./scene/network'), import('./models')])
})

const lotKeys = (plots: { block: [number, number]; lots: string[] }[]) => plots.flatMap(({ block, lots }) => lots.map((l) => `${block[0]},${block[1]},${l}`))
const escapeRegExp = (s: string) => s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')
const read = (path: string) => readFileSync(new URL(path, import.meta.url), 'utf8')

describe('registre des lieux', () => {
  it('chaque lieu a un identifiant et un numéro uniques', () => {
    const ids = places.PLACE_LIST.map((p) => p.id)
    expect(new Set(ids).size).toBe(ids.length)
    expect(places.PLACE_LIST.map((p) => p.number)).toEqual(ids.map((_, i) => i + 1))
  })

  it('chaque lieu a son contenu dans content.ts', () => {
    const content: Record<string, unknown[]> = {
      experience: JOBS,
      formation: SCHOOLS,
      competences: SKILLS,
      interets: INTERESTS,
      contact: SOCIALS,
      opensource: DEPOT_PROJECTS,
      gymzo: PROJECTS.filter((p) => p.slug === 'gymzo'),
      zocity: PROJECTS.filter((p) => p.slug === 'zocity'),
    }
    for (const { id } of places.PLACE_LIST) {
      expect(content, `lieu « ${id} » sans contenu déclaré dans ce test`).toHaveProperty(id)
      expect(content[id].length, `lieu « ${id} » sans contenu`).toBeGreaterThan(0)
    }
  })

  it('chaque projet hors dépôt a son bâtiment, et le dépôt existe', () => {
    for (const p of PROJECTS.filter((p) => !p.depot)) expect(places.PLACES[p.slug], `projet « ${p.slug} » sans lieu`).toBeDefined()
    if (DEPOT_PROJECTS.length) expect(places.PLACES.opensource).toBeDefined()
  })

  it('chaque bâtiment charge un modèle qui existe, et le modèle est préchargé', () => {
    const source = read('./buildings.tsx')
    const preloaded = models.MODEL_URLS
    for (const { id, Model } of places.PLACE_LIST) {
      const body = source.split(new RegExp(`export function ${Model.name}\\(`))[1]?.split(/\nexport function /)[0]
      const url = body?.match(/<Baked url="(\/city\/[\w-]+\.glb)"/)?.[1]
      expect(url, `lieu « ${id} » : aucun <Baked url> trouvé pour ${Model.name} dans buildings.tsx`).toBeDefined()
      expect(existsSync(new URL(`../../public${url}`, import.meta.url)), `${url} absent de public/`).toBe(true)
      expect(preloaded, `${url} absent de MODEL_URLS`).toContain(url)
    }
  })

  it('tous les modèles listés existent', () => {
    for (const url of models.MODEL_URLS) expect(existsSync(new URL(`../../public${url}`, import.meta.url)), `${url} absent de public/`).toBe(true)
  })
})

describe('plan de la ville', () => {
  it('aucun lot n’est pris deux fois, y compris par le terrain réservé', () => {
    const keys = lotKeys(places.PLOTS)
    const dup = keys.filter((k, i) => keys.indexOf(k) !== i)
    expect(dup, `lots pris deux fois : ${dup.join(' ; ')}`).toEqual([])
  })

  it('chaque lot est dans un bloc qui existe', () => {
    const blocks = new Set(layout.BLOCKS.map(([x, z]) => `${x},${z}`))
    for (const { block } of places.PLOTS) expect(blocks.has(`${block[0]},${block[1]}`), `bloc ${block} hors plan`).toBe(true)
  })

  it('deux lieux d’un même bloc ont des marqueurs distincts', () => {
    const byBlock = new Map<string, string[]>()
    for (const p of places.PLACE_LIST) {
      const key = `${p.plot.block[0]},${p.plot.block[1]}`
      const look = `${p.markerShift?.join(',') ?? '-'}|${p.label ?? 'right'}`
      byBlock.set(key, [...(byBlock.get(key) ?? []), look])
    }
    for (const [block, looks] of byBlock) expect(new Set(looks).size, `bloc ${block} : marqueurs identiques (${looks.join(' / ')})`).toBe(looks.length)
  })

  it('les rues forment un seul réseau connecté', () => {
    const { nodes, lanes } = network.ROADS
    expect(nodes.length).toBeGreaterThan(0)
    const seen = new Set([0])
    const queue = [0]
    while (queue.length) {
      const n = queue.pop()!
      for (const l of lanes) {
        if (l.from !== n || seen.has(l.to)) continue
        seen.add(l.to)
        queue.push(l.to)
      }
    }
    expect(seen.size, `${nodes.length - seen.size} nœud(s) de rue isolé(s)`).toBe(nodes.length)
  })
})

describe('liens', () => {
  it('les liens GitHub et LinkedIn sont en https', () => {
    for (const p of PROJECTS) if (p.github) expect(p.github, p.slug).toMatch(/^https:\/\/github\.com\/[\w.-]+\/[\w.-]+$/)
    expect(CONTACT.github).toMatch(/^https:\/\/github\.com\/[\w.-]+$/)
    expect(CONTACT.linkedin).toMatch(/^https:\/\/www\.linkedin\.com\//)
  })

  it('la preuve, la version et l’installation d’un projet restent cohérentes avec son dépôt', () => {
    for (const p of PROJECTS) {
      if (p.evidence) expect(p.evidence, p.slug).toMatch(new RegExp(`^${escapeRegExp(p.github!)}/(blob|tree)/main/[\\w./-]+$`))
      if (p.release) expect(p.release, p.slug).toMatch(/^\d+\.\d+\.\d+$/)
      expect(Boolean(p.release), `${p.slug} : version et installation vont ensemble`).toBe(Boolean(p.install?.length))
    }
  })

  it('chaque projet a un lien GitHub ou une page de présentation', () => {
    for (const p of PROJECTS) expect(p.github ?? p.caseStudy, `projet « ${p.slug} » sans lien`).toBeTruthy()
  })
})
