import { memo, useState } from 'react'
import type { FormEvent } from 'react'

import {
  CHECKPOINT_INTERVALS,
  DEFAULT_CHECKPOINT_INTERVAL,
  DEFAULT_LOAD_LB,
  MAX_DEPARTURE_DAYS_AHEAD,
  MAX_LOAD_LB,
} from '../../constants/trip'
import type { CheckpointInterval, Place, TripRequest } from '../../types'
import { addDays, nextFullHour, toDateTimeLocalValue } from '../../utils/time'
import { PlaceAutocomplete } from '../PlaceAutocomplete'

import styles from './TripForm.module.css'

export interface TripFormProps {
  submitting: boolean
  onSubmit: (request: TripRequest) => void
}

function validate(origin: Place | null, destination: Place | null, loadLb: number): string | null {
  if (!origin || !destination) return 'Choose an origin and a destination from the suggestions.'
  if (origin.lat === destination.lat && origin.lon === destination.lon) {
    return 'Origin and destination must be different.'
  }
  if (!Number.isFinite(loadLb) || loadLb < 0 || loadLb > MAX_LOAD_LB) {
    return `Load weight must be between 0 and ${MAX_LOAD_LB.toLocaleString()} lb.`
  }
  return null
}

export const TripForm = memo(function TripForm({ submitting, onSubmit }: TripFormProps) {
  const [origin, setOrigin] = useState<Place | null>(null)
  const [destination, setDestination] = useState<Place | null>(null)
  const [departure, setDeparture] = useState(() => toDateTimeLocalValue(nextFullHour()))
  const [loadLb, setLoadLb] = useState(String(DEFAULT_LOAD_LB))
  const [interval, setCheckpointInterval] = useState<CheckpointInterval>(
    DEFAULT_CHECKPOINT_INTERVAL,
  )
  const [error, setError] = useState<string | null>(null)

  const now = new Date()
  const minDeparture = toDateTimeLocalValue(now)
  const maxDeparture = toDateTimeLocalValue(addDays(now, MAX_DEPARTURE_DAYS_AHEAD))

  const handleSubmit = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    const load = Number(loadLb)
    const validationError = validate(origin, destination, load)
    setError(validationError)
    if (validationError || !origin || !destination) return

    onSubmit({
      origin,
      destination,
      departure_time: new Date(departure).toISOString(),
      load_lb: load,
      checkpoint_interval_miles: interval,
    })
  }

  return (
    <form className={styles.form} onSubmit={handleSubmit} noValidate>
      <PlaceAutocomplete
        label="Origin"
        placeholder="City or address"
        value={origin}
        onChange={setOrigin}
      />
      <PlaceAutocomplete
        label="Destination"
        placeholder="City or address"
        value={destination}
        onChange={setDestination}
      />

      <div className={styles.row}>
        <label className={styles.field}>
          <span className={styles.label}>Departure</span>
          <input
            type="datetime-local"
            value={departure}
            min={minDeparture}
            max={maxDeparture}
            required
            onChange={(event) => setDeparture(event.target.value)}
          />
        </label>
        <label className={styles.field}>
          <span className={styles.label}>Load (lb)</span>
          <input
            type="number"
            inputMode="numeric"
            min={0}
            max={MAX_LOAD_LB}
            step={500}
            value={loadLb}
            onChange={(event) => setLoadLb(event.target.value)}
          />
        </label>
      </div>

      <fieldset className={styles.intervals}>
        <legend className={styles.label}>Weather checkpoint every</legend>
        <div className={styles.segmented}>
          {CHECKPOINT_INTERVALS.map((option) => (
            <label
              key={option}
              className={option === interval ? styles.optionActive : styles.option}
            >
              <input
                type="radio"
                name="interval"
                value={option}
                checked={option === interval}
                onChange={() => setCheckpointInterval(option)}
              />
              {option} mi
            </label>
          ))}
        </div>
      </fieldset>

      {error && (
        <p className={styles.error} role="alert">
          {error}
        </p>
      )}

      <button type="submit" className={styles.submit} disabled={submitting}>
        {submitting ? 'Planning…' : 'Plan routes'}
      </button>
    </form>
  )
})
