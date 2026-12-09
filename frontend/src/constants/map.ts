import type { ExpressionSpecification } from 'maplibre-gl'

import { RISK_COLORS, RISK_LEVELS } from './risk'

export const MAP_ID = 'tripMap'
export const MAP_STYLE_URL = 'https://tiles.openfreemap.org/styles/positron'
export const INITIAL_VIEW_STATE = { longitude: -98.5, latitude: 39.5, zoom: 3.6 }
export const FIT_BOUNDS_PADDING = { top: 80, right: 64, bottom: 190, left: 64 }

export const SOURCE_IDS = {
  routes: 'routes',
  checkpoints: 'checkpoints',
  heatmap: 'heatmap',
} as const

export const LAYER_IDS = {
  routeCasing: 'route-casing',
  routeLine: 'route-line',
  routeHitArea: 'route-hit-area',
  checkpoints: 'checkpoints',
  heatmap: 'heatmap',
} as const

export const INACTIVE_ROUTE_COLOR = '#98a2b3'

export const RISK_COLOR_EXPRESSION = [
  'match',
  ['get', 'level'],
  ...RISK_LEVELS.flatMap((level) => [level, RISK_COLORS[level]]),
  INACTIVE_ROUTE_COLOR,
] as unknown as ExpressionSpecification
