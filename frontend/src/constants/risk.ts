import type { RecommendationReason, RiskLevel } from '../types'

export const RISK_LEVELS: readonly RiskLevel[] = ['LOW', 'MODERATE', 'HIGH', 'SEVERE', 'NO_TRAVEL']

export const RISK_COLORS: Record<RiskLevel, string> = {
  LOW: '#2f9e44',
  MODERATE: '#f2b705',
  HIGH: '#f76707',
  SEVERE: '#e03131',
  NO_TRAVEL: '#6741d9',
}

export const RISK_LABELS: Record<RiskLevel, string> = {
  LOW: 'Low',
  MODERATE: 'Moderate',
  HIGH: 'High',
  SEVERE: 'Severe',
  NO_TRAVEL: 'No Travel',
}

export const MAX_RISK_SCORE = RISK_LEVELS.length - 1

export const RECOMMENDATION_REASONS: Record<RecommendationReason, string> = {
  only_route: 'Only route available',
  fewest_no_travel_miles: 'Fewest No Travel miles',
  fewest_severe_miles: 'Fewest Severe miles',
  fewest_high_miles: 'Fewest High miles',
  lowest_average_risk: 'Lowest average risk',
  shortest_duration: 'Shortest travel time',
  tied: 'Tied with another route',
}
