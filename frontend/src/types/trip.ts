import type { Place } from './place'
import type { RiskLevel } from './risk'

export type CheckpointInterval = 10 | 25 | 50

export type LonLat = [number, number]

export interface TripRequest {
  origin: Place
  destination: Place
  departure_time: string
  load_lb: number
  checkpoint_interval_miles: CheckpointInterval
}

export interface CheckpointWeather {
  wind_mph: number
  rain_in_per_hr: number
  snow_in_per_hr: number
}

export interface CheckpointRisk {
  level: RiskLevel
  wind_level: RiskLevel
  rain_level: RiskLevel
  snow_level: RiskLevel
  load_adjusted: boolean
}

export interface Checkpoint {
  mile: number
  lat: number
  lon: number
  eta: string
  weather: CheckpointWeather
  risk: CheckpointRisk
}

export interface RouteSegment {
  from_mile: number
  to_mile: number
  level: RiskLevel
  coordinates: LonLat[]
}

export interface RouteSummary {
  miles_by_level: Record<RiskLevel, number>
  average_risk: number
  travelable: boolean
}

export interface RoutePlan {
  id: string
  distance_miles: number
  duration_seconds: number
  summary: RouteSummary
  segments: RouteSegment[]
  checkpoints: Checkpoint[]
}

export type RecommendationReason =
  | 'only_route'
  | 'fewest_no_travel_miles'
  | 'fewest_severe_miles'
  | 'fewest_high_miles'
  | 'lowest_average_risk'
  | 'shortest_duration'
  | 'tied'

export interface Recommendation {
  route_id: string
  reason: RecommendationReason
  ranked_route_ids: string[]
}

export interface TripPlan {
  recommendation: Recommendation
  routes: RoutePlan[]
}
