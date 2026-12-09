import type { Place } from '../types'

import { requestJson } from './client'

export function searchPlaces(query: string, signal?: AbortSignal): Promise<Place[]> {
  return requestJson<Place[]>(`/places/?q=${encodeURIComponent(query)}`, { signal })
}
