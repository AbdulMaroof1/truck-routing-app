import { useEffect, useState } from 'react'

import { searchPlaces } from '../api'
import { MIN_PLACE_QUERY_LENGTH, PLACE_SEARCH_DEBOUNCE_MS } from '../constants/trip'
import type { Place } from '../types'

import { useDebouncedValue } from './useDebouncedValue'

interface SearchResult {
  query: string
  places: Place[]
  error: string | null
}

export interface PlaceSearch {
  suggestions: Place[]
  loading: boolean
  error: string | null
}

const EMPTY: Place[] = []

export function usePlaceSearch(query: string, enabled: boolean): PlaceSearch {
  const debouncedQuery = useDebouncedValue(query.trim(), PLACE_SEARCH_DEBOUNCE_MS)
  const active = enabled && debouncedQuery.length >= MIN_PLACE_QUERY_LENGTH
  const [result, setResult] = useState<SearchResult | null>(null)

  useEffect(() => {
    if (!active) return

    const controller = new AbortController()
    searchPlaces(debouncedQuery, controller.signal)
      .then((places) => setResult({ query: debouncedQuery, places, error: null }))
      .catch((error: unknown) => {
        if (controller.signal.aborted) return
        const message = error instanceof Error ? error.message : 'Search failed.'
        setResult({ query: debouncedQuery, places: EMPTY, error: message })
      })

    return () => controller.abort()
  }, [active, debouncedQuery])

  const current = active && result?.query === debouncedQuery ? result : null
  return {
    suggestions: current?.places ?? EMPTY,
    loading: active && current === null,
    error: current?.error ?? null,
  }
}
