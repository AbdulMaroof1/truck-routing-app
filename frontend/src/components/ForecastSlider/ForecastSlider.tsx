import { useMap } from '@vis.gl/react-maplibre'
import type { FeatureCollection, Point } from 'geojson'
import type { GeoJSONSource } from 'maplibre-gl'
import { useMemo, useState } from 'react'
import type { ChangeEvent } from 'react'

import { MAP_ID, SOURCE_IDS } from '../../constants/map'
import { formatDateTime } from '../../utils/format'
import type { HeatmapProperties } from '../../utils/geojson'
import { addHours } from '../../utils/time'

import styles from './ForecastSlider.module.css'

export interface ForecastSliderProps {
  frames: readonly FeatureCollection<Point, HeatmapProperties>[]
  start: string
}

export function ForecastSlider({ frames, start }: ForecastSliderProps) {
  const maps = useMap()
  const [hour, setHour] = useState(0)
  const startDate = useMemo(() => new Date(start), [start])
  const lastHour = frames.length - 1

  const handleChange = (event: ChangeEvent<HTMLInputElement>) => {
    const nextHour = Number(event.target.value)
    setHour(nextHour)
    const frame = frames[nextHour]
    const source = maps[MAP_ID]?.getSource<GeoJSONSource>(SOURCE_IDS.heatmap)
    if (frame && source) {
      source.setData(frame)
    }
  }

  return (
    <div className={styles.panel}>
      <div className={styles.header}>
        <span className={styles.title}>Weather risk forecast</span>
        <span className={styles.time}>
          +{hour} h · {formatDateTime(addHours(startDate, hour))}
        </span>
      </div>
      <input
        className={styles.slider}
        type="range"
        min={0}
        max={lastHour}
        step={1}
        value={hour}
        aria-label="Forecast hour after departure"
        onChange={handleChange}
      />
      <div className={styles.scale}>
        <span>Departure</span>
        <span>+{lastHour / 2} h</span>
        <span>+{lastHour} h</span>
      </div>
    </div>
  )
}
