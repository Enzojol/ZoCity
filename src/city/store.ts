// État de la page et dimensions fixes du diorama.
import { create } from 'zustand'

export type PlaceId = string

/** loading : modèles et shaders, derrière l'écran de chargement. descent : le vol d'ouverture. city : exploration libre. */
export type Phase = 'loading' | 'descent' | 'city'

interface VilleState {
  phase: Phase
  focus: PlaceId | null
  hovered: PlaceId | null
  setPhase: (phase: Phase) => void
  setFocus: (id: PlaceId | null) => void
  setHovered: (id: PlaceId | null) => void
}

export const useVille = create<VilleState>((set) => ({
  phase: 'loading',
  focus: null,
  hovered: null,
  setPhase: (phase) => set({ phase }),
  // Un lieu ne s'ouvre qu'une fois la ville libre : pendant le chargement et la descente, les commandes invisibles du HUD ne doivent rien déclencher
  setFocus: (focus) => set((s) => (focus === null || s.phase === 'city' ? { focus, hovered: null } : {})),
  setHovered: (hovered) => set({ hovered }),
}))

export type V3 = [number, number, number]

/** Mouvement réduit : lu une fois au chargement, la ville garde son image mais ne s'anime plus. */
export const REDUCED_MOTION = window.matchMedia('(prefers-reduced-motion: reduce)').matches

/** Le socle, et son centre au sol. */
export const PLINTH = { xMin: -19.25, xMax: 11.25, zMin: -11.25, zMax: 13, bottom: -3.4 }
export const CENTER: V3 = [(PLINTH.xMin + PLINTH.xMax) / 2, 0, (PLINTH.zMin + PLINTH.zMax) / 2]

export const FOV_FAR = 22
export const FOV_CLOSE = 38
/** Élévation et azimut de la vue d'arrivée. */
export const REST_ELEVATION = 0.46
export const REST_AZIMUTH = -0.47

/** Sur un écran en hauteur, la largeur manque et la hauteur abonde : la vue d'arrivée plonge davantage. */
export function restElevation(aspect: number) {
  return REST_ELEVATION + Math.max(0, 1 - aspect) * 0.36
}
