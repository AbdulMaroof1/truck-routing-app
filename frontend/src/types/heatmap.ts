import type { LonLat } from './trip'

export interface Heatmap {
  start: string
  points: LonLat[]
  frames: number[][]
}
