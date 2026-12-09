import { Layer, Source } from '@vis.gl/react-maplibre'
import type { FeatureCollection, Point } from 'geojson'
import type { CircleLayerSpecification } from 'maplibre-gl'
import { memo } from 'react'

import { LAYER_IDS, SOURCE_IDS } from '../../constants/map'
import { RISK_COLORS } from '../../constants/risk'
import type { HeatmapProperties } from '../../utils/geojson'

// MapLibre's native heatmap colours by accumulated density, so a sparse grid never reaches the
// colour of its actual risk. Blurred circles coloured by each point's own value stay true to the
// legend. Radii follow ground distance (doubling per zoom level) so neighbouring cells overlap.
const HEAT_LAYOUT: CircleLayerSpecification['layout'] = {
  'circle-sort-key': ['get', 'intensity'],
}

const HEAT_PAINT: CircleLayerSpecification['paint'] = {
  'circle-radius': ['interpolate', ['exponential', 2], ['zoom'], 3, 4, 10, 520],
  'circle-blur': 1,
  'circle-color': [
    'interpolate',
    ['linear'],
    ['get', 'intensity'],
    0,
    RISK_COLORS.LOW,
    1,
    RISK_COLORS.MODERATE,
    2,
    RISK_COLORS.HIGH,
    3,
    RISK_COLORS.SEVERE,
    4,
    RISK_COLORS.NO_TRAVEL,
  ],
  'circle-opacity': ['interpolate', ['linear'], ['get', 'intensity'], 0, 0.12, 1, 0.3, 2, 0.42],
  'circle-opacity-transition': { duration: 0 },
  'circle-color-transition': { duration: 0 },
}

export interface HeatmapLayerProps {
  initialFrame: FeatureCollection<Point, HeatmapProperties>
}

export const HeatmapLayer = memo(function HeatmapLayer({ initialFrame }: HeatmapLayerProps) {
  return (
    <Source id={SOURCE_IDS.heatmap} type="geojson" data={initialFrame}>
      <Layer
        id={LAYER_IDS.heatmap}
        type="circle"
        beforeId={LAYER_IDS.routeCasing}
        layout={HEAT_LAYOUT}
        paint={HEAT_PAINT}
      />
    </Source>
  )
})
