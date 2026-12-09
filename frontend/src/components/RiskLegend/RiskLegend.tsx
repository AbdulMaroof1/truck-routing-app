import { RISK_COLORS, RISK_LABELS, RISK_LEVELS } from '../../constants/risk'

import styles from './RiskLegend.module.css'

export function RiskLegend() {
  return (
    <ul className={styles.legend} aria-label="Risk levels">
      {RISK_LEVELS.map((level) => (
        <li key={level} className={styles.item}>
          <span className={styles.swatch} style={{ backgroundColor: RISK_COLORS[level] }} />
          {RISK_LABELS[level]}
        </li>
      ))}
    </ul>
  )
}
