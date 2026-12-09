const SECONDS_PER_MINUTE = 60
const MINUTES_PER_HOUR = 60

const etaFormatter = new Intl.DateTimeFormat(undefined, {
  weekday: 'short',
  hour: 'numeric',
  minute: '2-digit',
  hour12: true,
})

export function formatMiles(miles: number): string {
  return `${miles >= 100 ? Math.round(miles) : miles.toFixed(1)} mi`
}

export function formatDuration(seconds: number): string {
  const totalMinutes = Math.round(seconds / SECONDS_PER_MINUTE)
  const hours = Math.floor(totalMinutes / MINUTES_PER_HOUR)
  const minutes = totalMinutes % MINUTES_PER_HOUR
  return hours > 0 ? `${hours} h ${minutes} min` : `${minutes} min`
}

export function formatDateTime(value: string | Date): string {
  return etaFormatter.format(typeof value === 'string' ? new Date(value) : value)
}

export function formatRate(inchesPerHour: number): string {
  return `${inchesPerHour.toFixed(2)} in/hr`
}

export function formatWind(mph: number): string {
  return `${Math.round(mph)} mph`
}

export function routeName(routeId: string, routeIds: readonly string[]): string {
  const index = routeIds.indexOf(routeId)
  return `Route ${String.fromCharCode('A'.charCodeAt(0) + Math.max(index, 0))}`
}
