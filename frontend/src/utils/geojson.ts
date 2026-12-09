import type { Feature, FeatureCollection, LineString, Point } from 'geojson'

import type { Heatmap, LonLat, RiskLevel, RoutePlan } from '../types'

export interface SegmentProperties {
  routeId: string
  level: RiskLevel
}

export interface CheckpointProperties {
  routeId: string
  index: number
  level: RiskLevel
}

export interface HeatmapProperties {
  intensity: number
}

export type Bounds = [LonLat, LonLat]

export function routesToSegments(
  routes: readonly RoutePlan[],
): FeatureCollection<LineString, SegmentProperties> {
  return {
    type: 'FeatureCollection',
    features: routes.flatMap((route) =>
      route.segments.map((segment): Feature<LineString, SegmentProperties> => ({
        type: 'Feature',
        geometry: { type: 'LineString', coordinates: segment.coordinates },
        properties: { routeId: route.id, level: segment.level },
      })),
    ),
  }
}

export function routesToCheckpoints(
  routes: readonly RoutePlan[],
): FeatureCollection<Point, CheckpointProperties> {
  return {
    type: 'FeatureCollection',
    features: routes.flatMap((route) =>
      route.checkpoints.map((checkpoint, index): Feature<Point, CheckpointProperties> => ({
        type: 'Feature',
        geometry: { type: 'Point', coordinates: [checkpoint.lon, checkpoint.lat] },
        properties: { routeId: route.id, index, level: checkpoint.risk.level },
      })),
    ),
  }
}

export function heatmapToFrames(heatmap: Heatmap): FeatureCollection<Point, HeatmapProperties>[] {
  return heatmap.frames.map((frame) => ({
    type: 'FeatureCollection',
    features: heatmap.points.map((coordinates, index): Feature<Point, HeatmapProperties> => ({
      type: 'Feature',
      geometry: { type: 'Point', coordinates },
      properties: { intensity: frame[index] ?? 0 },
    })),
  }))
}

export function routesBounds(routes: readonly RoutePlan[]): Bounds | null {
  let west = Infinity
  let south = Infinity
  let east = -Infinity
  let north = -Infinity

  for (const route of routes) {
    for (const segment of route.segments) {
      for (const [lon, lat] of segment.coordinates) {
        west = Math.min(west, lon)
        east = Math.max(east, lon)
        south = Math.min(south, lat)
        north = Math.max(north, lat)
      }
    }
  }

  return Number.isFinite(west)
    ? [
        [west, south],
        [east, north],
      ]
    : null
}
