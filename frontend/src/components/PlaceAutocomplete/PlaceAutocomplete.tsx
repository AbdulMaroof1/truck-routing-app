import { useId, useState } from 'react'
import type { ChangeEvent, KeyboardEvent } from 'react'

import { usePlaceSearch } from '../../hooks/usePlaceSearch'
import type { Place } from '../../types'

import styles from './PlaceAutocomplete.module.css'

export interface PlaceAutocompleteProps {
  label: string
  placeholder: string
  value: Place | null
  onChange: (place: Place | null) => void
}

export function PlaceAutocomplete({ label, placeholder, value, onChange }: PlaceAutocompleteProps) {
  const inputId = useId()
  const listId = useId()
  const [text, setText] = useState(value?.label ?? '')
  const [open, setOpen] = useState(false)
  const [activeIndex, setActiveIndex] = useState(-1)

  const searching = open && value === null
  const { suggestions, loading, error } = usePlaceSearch(text, searching)
  const showList = searching && (suggestions.length > 0 || loading || error !== null)

  const select = (place: Place) => {
    setText(place.label)
    setOpen(false)
    setActiveIndex(-1)
    onChange(place)
  }

  const handleChange = (event: ChangeEvent<HTMLInputElement>) => {
    setText(event.target.value)
    setOpen(true)
    setActiveIndex(-1)
    if (value) onChange(null)
  }

  const handleKeyDown = (event: KeyboardEvent<HTMLInputElement>) => {
    if (!showList) return
    if (event.key === 'ArrowDown') {
      event.preventDefault()
      setActiveIndex((index) => Math.min(index + 1, suggestions.length - 1))
    } else if (event.key === 'ArrowUp') {
      event.preventDefault()
      setActiveIndex((index) => Math.max(index - 1, 0))
    } else if (event.key === 'Enter') {
      const place = suggestions[activeIndex] ?? suggestions[0]
      if (place) {
        event.preventDefault()
        select(place)
      }
    } else if (event.key === 'Escape') {
      setOpen(false)
    }
  }

  return (
    <div className={styles.field}>
      <label htmlFor={inputId} className={styles.label}>
        {label}
      </label>
      <input
        id={inputId}
        className={styles.input}
        type="text"
        role="combobox"
        autoComplete="off"
        aria-expanded={showList}
        aria-controls={listId}
        aria-invalid={text.length > 0 && value === null && !open}
        placeholder={placeholder}
        value={text}
        onChange={handleChange}
        onFocus={() => setOpen(true)}
        onBlur={() => setOpen(false)}
        onKeyDown={handleKeyDown}
      />
      {showList && (
        <ul id={listId} role="listbox" className={styles.list}>
          {loading && <li className={styles.status}>Searching…</li>}
          {error && <li className={styles.status}>{error}</li>}
          {!loading &&
            suggestions.map((place, index) => (
              <li
                key={`${place.lat},${place.lon},${place.label}`}
                role="option"
                aria-selected={index === activeIndex}
                className={index === activeIndex ? styles.optionActive : styles.option}
                onMouseDown={(event) => event.preventDefault()}
                onClick={() => select(place)}
              >
                {place.label}
              </li>
            ))}
        </ul>
      )}
    </div>
  )
}
