import { Map as MapView, NavigationControl, Popup } from '@vis.gl/react-maplibre'
import type { MapLayerMouseEvent, MapRef } from '@vis.gl/react-maplibre'
import type { FeatureCollection, Point } from 'geojson'
import { memo, useCallback, useEffect, useMemo, useRef, useState } from 'react'

import {
  FIT_BOUNDS_PADDING,
  INITIAL_VIEW_STATE,
  LAYER_IDS,
  MAP_ID,
  MAP_STYLE_URL,
} from '../../constants/map'
import type { RoutePlan } from '../../types'
import { routeName } from '../../utils/format'
import type { HeatmapProperties } from '../../utils/geojson'
import { routesBounds, routesToCheckpoints, routesToSegments } from '../../utils/geojson'

import { CheckpointLayer } from './CheckpointLayer'
import { CheckpointPopup } from './CheckpointPopup'
import { HeatmapLayer } from './HeatmapLayer'
import { RouteLayers } from './RouteLayers'

const INTERACTIVE_LAYER_IDS = [LAYER_IDS.checkpoints, LAYER_IDS.routeHitArea]
const EMPTY_ROUTES: RoutePlan[] = []

interface PopupTarget {
  routes: readonly RoutePlan[]
  routeId: string
  index: number
}

export interface RouteMapProps {
  routes: readonly RoutePlan[] | null
  selectedRouteId: string | null
  heatmapFrame: FeatureCollection<Point, HeatmapProperties> | null
  onSelectRoute: (routeId: string) => void
}

export const RouteMap = memo(function RouteMap({
  routes: routesProp,
  selectedRouteId,
  heatmapFrame,
  onSelectRoute,
}: RouteMapProps) {
  const routes = routesProp ?? EMPTY_ROUTES
  const mapRef = useRef<MapRef>(null)
  const [popupTarget, setPopupTarget] = useState<PopupTarget | null>(null)
  const [cursor, setCursor] = useState<string>()

  const segments = useMemo(() => routesToSegments(routes), [routes])
  const checkpoints = useMemo(() => routesToCheckpoints(routes), [routes])
  const routeIds = useMemo(() => routes.map((route) => route.id), [routes])

  useEffect(() => {
    const bounds = routesBounds(routes)
    if (bounds) {
      mapRef.current?.fitBounds(bounds, { padding: FIT_BOUNDS_PADDING, duration: 800 })
    }
  }, [routes])

  const handleClick = useCallback(
    (event: MapLayerMouseEvent) => {
      const feature = event.features?.[0]
      if (!feature) {
        setPopupTarget(null)
        return
      }
      const routeId = String(feature.properties.routeId)
      onSelectRoute(routeId)
      setPopupTarget(
        feature.layer.id === LAYER_IDS.checkpoints
          ? { routes, routeId, index: Number(feature.properties.index) }
          : null,
      )
    },
    [routes, onSelectRoute],
  )

  const handleMouseEnter = useCallback(() => setCursor('pointer'), [])
  const handleMouseLeave = useCallback(() => setCursor(undefined), [])
  const handlePopupClose = useCallback(() => setPopupTarget(null), [])

  const popupCheckpoint =
    popupTarget?.routes === routes
      ? routes.find((route) => route.id === popupTarget.routeId)?.checkpoints[popupTarget.index]
      : undefined

  return (
    <MapView
      id={MAP_ID}
      ref={mapRef}
      initialViewState={INITIAL_VIEW_STATE}
      mapStyle={MAP_STYLE_URL}
      interactiveLayerIds={INTERACTIVE_LAYER_IDS}
      cursor={cursor}
      onClick={handleClick}
      onMouseEnter={handleMouseEnter}
      onMouseLeave={handleMouseLeave}
    >
      <NavigationControl position="top-right" showCompass={false} />
      <RouteLayers data={segments} selectedRouteId={selectedRouteId} />
      <CheckpointLayer data={checkpoints} selectedRouteId={selectedRouteId} />
      {heatmapFrame && <HeatmapLayer initialFrame={heatmapFrame} />}
      {popupTarget && popupCheckpoint && (
        <Popup
          longitude={popupCheckpoint.lon}
          latitude={popupCheckpoint.lat}
          anchor="bottom"
          offset={10}
          maxWidth="280px"
          onClose={handlePopupClose}
        >
          <CheckpointPopup
            checkpoint={popupCheckpoint}
            routeName={routeName(popupTarget.routeId, routeIds)}
          />
        </Popup>
      )}
    </MapView>
  )
})
