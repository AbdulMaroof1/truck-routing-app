import { memo } from 'react'

import type { Checkpoint } from '../../types'
import { formatDateTime, formatMiles, formatRate, formatWind } from '../../utils/format'
import { RiskBadge } from '../RiskBadge'

import styles from './RouteMap.module.css'

export interface CheckpointPopupProps {
  checkpoint: Checkpoint
  routeName: string
}

export const CheckpointPopup = memo(function CheckpointPopup({
  checkpoint,
  routeName,
}: CheckpointPopupProps) {
  const { weather, risk } = checkpoint
  const rows = [
    { name: 'Wind', value: formatWind(weather.wind_mph), level: risk.wind_level },
    { name: 'Rain', value: formatRate(weather.rain_in_per_hr), level: risk.rain_level },
    { name: 'Snow', value: formatRate(weather.snow_in_per_hr), level: risk.snow_level },
  ]

  return (
    <div className={styles.popup}>
      <div className={styles.popupHeader}>
        <strong>
          {routeName} · mile {formatMiles(checkpoint.mile).replace(' mi', '')}
        </strong>
        <RiskBadge level={risk.level} />
      </div>
      <div className={styles.popupEta}>ETA {formatDateTime(checkpoint.eta)}</div>
      <table className={styles.popupTable}>
        <tbody>
          {rows.map((row) => (
            <tr key={row.name}>
              <th scope="row">{row.name}</th>
              <td>{row.value}</td>
              <td>
                <RiskBadge level={row.level} />
              </td>
            </tr>
          ))}
        </tbody>
      </table>
      {risk.load_adjusted && (
        <p className={styles.popupNote}>Raised by load weight in high wind.</p>
      )}
    </div>
  )
})
