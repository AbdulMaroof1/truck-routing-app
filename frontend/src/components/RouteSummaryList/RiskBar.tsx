import { RISK_COLORS, RISK_LABELS, RISK_LEVELS } from '../../constants/risk'
import type { RouteSummary } from '../../types'
import { formatMiles } from '../../utils/format'

import styles from './RouteSummaryList.module.css'

export interface RiskBarProps {
  summary: RouteSummary
  totalMiles: number
}

export function RiskBar({ summary, totalMiles }: RiskBarProps) {
  return (
    <div className={styles.riskBar} role="img" aria-label="Miles by risk level">
      {RISK_LEVELS.map((level) => {
        const miles = summary.miles_by_level[level]
        if (miles <= 0 || totalMiles <= 0) return null
        return (
          <span
            key={level}
            className={styles.riskBarSegment}
            style={{ width: `${(miles / totalMiles) * 100}%`, backgroundColor: RISK_COLORS[level] }}
            title={`${RISK_LABELS[level]}: ${formatMiles(miles)}`}
          />
        )
      })}
    </div>
  )
}
