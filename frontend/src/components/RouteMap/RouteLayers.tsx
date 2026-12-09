import { Layer, Source } from '@vis.gl/react-maplibre'
import type { FeatureCollection, LineString } from 'geojson'
import type { ExpressionSpecification, LineLayerSpecification } from 'maplibre-gl'
import { memo, useMemo } from 'react'

import {
  INACTIVE_ROUTE_COLOR,
  LAYER_IDS,
  RISK_COLOR_EXPRESSION,
  SOURCE_IDS,
} from '../../constants/map'
import type { SegmentProperties } from '../../utils/geojson'

type LineLayout = LineLayerSpecification['layout']
type LinePaint = LineLayerSpecification['paint']

const HIT_AREA_PAINT: LinePaint = { 'line-color': '#000000', 'line-opacity': 0, 'line-width': 18 }

export interface RouteLayersProps {
  data: FeatureCollection<LineString, SegmentProperties>
  selectedRouteId: string | null
}

export const RouteLayers = memo(function RouteLayers({ data, selectedRouteId }: RouteLayersProps) {
  const { layout, casingPaint, linePaint } = useMemo(() => {
    const isSelected: ExpressionSpecification = ['==', ['get', 'routeId'], selectedRouteId ?? '']
    const lineLayout: LineLayout = {
      'line-join': 'round',
      'line-cap': 'round',
      'line-sort-key': ['case', isSelected, 1, 0],
    }
    const casing: LinePaint = {
      'line-color': '#ffffff',
      'line-width': ['case', isSelected, 10, 6],
    }
    const line: LinePaint = {
      'line-color': ['case', isSelected, RISK_COLOR_EXPRESSION, INACTIVE_ROUTE_COLOR],
      'line-width': ['case', isSelected, 6, 3.5],
      'line-opacity': ['case', isSelected, 1, 0.85],
    }
    return { layout: lineLayout, casingPaint: casing, linePaint: line }
  }, [selectedRouteId])

  return (
    <Source id={SOURCE_IDS.routes} type="geojson" data={data}>
      <Layer id={LAYER_IDS.routeCasing} type="line" layout={layout} paint={casingPaint} />
      <Layer id={LAYER_IDS.routeLine} type="line" layout={layout} paint={linePaint} />
      <Layer id={LAYER_IDS.routeHitArea} type="line" paint={HIT_AREA_PAINT} />
    </Source>
  )
})
