import { memo } from 'react'

import { RECOMMENDATION_REASONS, RISK_COLORS, RISK_LABELS } from '../../constants/risk'
import type { RecommendationReason, RiskLevel, RoutePlan } from '../../types'
import { formatDuration, formatMiles } from '../../utils/format'

import { RiskBar } from './RiskBar'
import styles from './RouteSummaryList.module.css'

const HIGHLIGHTED_LEVELS: readonly RiskLevel[] = ['NO_TRAVEL', 'SEVERE', 'HIGH']

export interface RouteSummaryCardProps {
  route: RoutePlan
  name: string
  rank: number
  selected: boolean
  recommendationReason: RecommendationReason | null
  onSelect: (routeId: string) => void
}

export const RouteSummaryCard = memo(function RouteSummaryCard({
  route,
  name,
  rank,
  selected,
  recommendationReason,
  onSelect,
}: RouteSummaryCardProps) {
  const { summary } = route
  const className = [styles.card, selected && styles.cardSelected].filter(Boolean).join(' ')

  return (
    <li>
      <button
        type="button"
        className={className}
        aria-pressed={selected}
        onClick={() => onSelect(route.id)}
      >
        <div className={styles.cardHeader}>
          <span className={styles.rank}>#{rank}</span>
          <span className={styles.routeName}>{name}</span>
          {recommendationReason && <span className={styles.recommended}>Recommended</span>}
          {!summary.travelable && <span className={styles.blocked}>Not travelable</span>}
        </div>

        <div className={styles.metrics}>
          <span>{formatMiles(route.distance_miles)}</span>
          <span>{formatDuration(route.duration_seconds)}</span>
          <span>Avg risk {summary.average_risk.toFixed(2)}</span>
        </div>

        <RiskBar summary={summary} totalMiles={route.distance_miles} />

        <div className={styles.levelMiles}>
          {HIGHLIGHTED_LEVELS.map((level) => (
            <span key={level} className={styles.levelMile}>
              <span className={styles.dot} style={{ backgroundColor: RISK_COLORS[level] }} />
              {RISK_LABELS[level]} {formatMiles(summary.miles_by_level[level])}
            </span>
          ))}
        </div>

        {recommendationReason && (
          <p className={styles.reason}>{RECOMMENDATION_REASONS[recommendationReason]}</p>
        )}
      </button>
    </li>
  )
})
