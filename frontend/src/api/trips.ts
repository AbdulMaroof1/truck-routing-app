import type { Heatmap, TripPlan, TripRequest } from '../types'

import { requestJson } from './client'

export function planTrip(request: TripRequest, signal?: AbortSignal): Promise<TripPlan> {
  return requestJson<TripPlan>('/trips/plan/', {
    method: 'POST',
    body: JSON.stringify(request),
    signal,
  })
}

export function fetchHeatmap(request: TripRequest, signal?: AbortSignal): Promise<Heatmap> {
  return requestJson<Heatmap>('/trips/heatmap/', {
    method: 'POST',
    body: JSON.stringify(request),
    signal,
  })
}
