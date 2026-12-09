import type { CheckpointInterval } from '../types'

export const CHECKPOINT_INTERVALS: readonly CheckpointInterval[] = [10, 25, 50]
export const DEFAULT_CHECKPOINT_INTERVAL: CheckpointInterval = 25
export const DEFAULT_LOAD_LB = 35_000
export const MAX_LOAD_LB = 120_000
export const MAX_DEPARTURE_DAYS_AHEAD = 7
export const MIN_PLACE_QUERY_LENGTH = 2
export const PLACE_SEARCH_DEBOUNCE_MS = 300
