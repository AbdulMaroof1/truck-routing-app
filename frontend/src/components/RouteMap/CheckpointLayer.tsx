import { Layer, Source } from '@vis.gl/react-maplibre'
import type { FeatureCollection, Point } from 'geojson'
import type { CircleLayerSpecification, ExpressionSpecification } from 'maplibre-gl'
import { memo, useMemo } from 'react'

import { LAYER_IDS, RISK_COLOR_EXPRESSION, SOURCE_IDS } from '../../constants/map'
import type { CheckpointProperties } from '../../utils/geojson'

export interface CheckpointLayerProps {
  data: FeatureCollection<Point, CheckpointProperties>
  selectedRouteId: string | null
}

export const CheckpointLayer = memo(function CheckpointLayer({
  data,
  selectedRouteId,
}: CheckpointLayerProps) {
  const { layout, paint } = useMemo(() => {
    const isSelected: ExpressionSpecification = ['==', ['get', 'routeId'], selectedRouteId ?? '']
    const circleLayout: CircleLayerSpecification['layout'] = {
      'circle-sort-key': ['case', isSelected, 1, 0],
    }
    const circlePaint: CircleLayerSpecification['paint'] = {
      'circle-color': RISK_COLOR_EXPRESSION,
      'circle-radius': [
        'interpolate',
        ['linear'],
        ['zoom'],
        4,
        ['case', isSelected, 3.5, 2],
        10,
        ['case', isSelected, 7, 4],
      ],
      'circle-stroke-color': '#ffffff',
      'circle-stroke-width': ['case', isSelected, 1.5, 0.5],
      'circle-opacity': ['case', isSelected, 1, 0.55],
      'circle-stroke-opacity': ['case', isSelected, 1, 0.55],
    }
    return { layout: circleLayout, paint: circlePaint }
  }, [selectedRouteId])

  return (
    <Source id={SOURCE_IDS.checkpoints} type="geojson" data={data}>
      <Layer id={LAYER_IDS.checkpoints} type="circle" layout={layout} paint={paint} />
    </Source>
  )
})
