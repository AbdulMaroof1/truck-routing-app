import { RISK_COLORS, RISK_LABELS } from '../../constants/risk'
import type { RiskLevel } from '../../types'

import styles from './RiskBadge.module.css'

export interface RiskBadgeProps {
  level: RiskLevel
}

export function RiskBadge({ level }: RiskBadgeProps) {
  return (
    <span className={styles.badge} style={{ backgroundColor: RISK_COLORS[level] }}>
      {RISK_LABELS[level]}
    </span>
  )
}
