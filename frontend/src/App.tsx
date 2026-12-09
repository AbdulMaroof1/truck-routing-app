import { MapProvider } from '@vis.gl/react-maplibre'
import { useCallback, useMemo, useState } from 'react'

import { fetchHeatmap, planTrip } from './api'
import { ForecastSlider } from './components/ForecastSlider'
import { RiskLegend } from './components/RiskLegend'
import { RouteMap } from './components/RouteMap'
import { RouteSummaryList } from './components/RouteSummaryList'
import { TripForm } from './components/TripForm'
import { useAsyncTask } from './hooks/useAsyncTask'
import type { Heatmap, TripPlan, TripRequest } from './types'
import { heatmapToFrames } from './utils/geojson'

import styles from './App.module.css'

export function App() {
  const { state: planState, run: runPlan } = useAsyncTask<TripPlan>()
  const { state: heatmapState, run: runHeatmap, reset: resetHeatmap } = useAsyncTask<Heatmap>()
  const [chosenRouteId, setChosenRouteId] = useState<string | null>(null)
  const [requestCount, setRequestCount] = useState(0)

  const plan = planState.status === 'success' ? planState.data : null
  const heatmap = heatmapState.status === 'success' ? heatmapState.data : null
  const selectedRouteId = chosenRouteId ?? plan?.recommendation.route_id ?? null

  const heatmapFrames = useMemo(() => (heatmap ? heatmapToFrames(heatmap) : null), [heatmap])

  const handleSubmit = useCallback(
    async (request: TripRequest) => {
      setChosenRouteId(null)
      setRequestCount((count) => count + 1)
      resetHeatmap()
      const result = await runPlan((signal) => planTrip(request, signal))
      if (result) {
        await runHeatmap((signal) => fetchHeatmap(request, signal))
      }
    },
    [runPlan, runHeatmap, resetHeatmap],
  )

  return (
    <MapProvider>
      <div className={styles.app}>
        <aside className={styles.sidebar}>
          <header className={styles.header}>
            <h1 className={styles.title}>Truck Route Planner</h1>
            <p className={styles.subtitle}>
              Compare routes by forecast weather at your arrival time, load weight and travel time.
            </p>
          </header>

          <TripForm submitting={planState.status === 'loading'} onSubmit={handleSubmit} />

          {planState.status === 'loading' && (
            <p className={styles.status}>Fetching routes and forecasts…</p>
          )}
          {planState.status === 'error' && (
            <p className={styles.error} role="alert">
              {planState.error}
            </p>
          )}
          {plan && (
            <section className={styles.results} aria-label="Route options">
              <h2 className={styles.sectionTitle}>Route options</h2>
              <RouteSummaryList
                plan={plan}
                selectedRouteId={selectedRouteId ?? ''}
                onSelect={setChosenRouteId}
              />
            </section>
          )}
        </aside>

        <main className={styles.mapArea}>
          <RouteMap
            routes={plan?.routes ?? null}
            selectedRouteId={selectedRouteId}
            heatmapFrame={heatmapFrames?.[0] ?? null}
            onSelectRoute={setChosenRouteId}
          />
          <div className={styles.legend}>
            <RiskLegend />
          </div>
          <div className={styles.forecast}>
            {heatmap && heatmapFrames && (
              <ForecastSlider key={requestCount} frames={heatmapFrames} start={heatmap.start} />
            )}
            {heatmapState.status === 'loading' && (
              <p className={styles.overlayStatus}>Loading forecast heatmap…</p>
            )}
            {heatmapState.status === 'error' && (
              <p className={styles.overlayError}>Heatmap unavailable: {heatmapState.error}</p>
            )}
          </div>
        </main>
      </div>
    </MapProvider>
  )
}
