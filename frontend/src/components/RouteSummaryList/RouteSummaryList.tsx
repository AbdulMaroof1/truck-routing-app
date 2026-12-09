import { memo, useMemo } from 'react'

import type { TripPlan } from '../../types'
import { routeName } from '../../utils/format'

import { RouteSummaryCard } from './RouteSummaryCard'
import styles from './RouteSummaryList.module.css'

export interface RouteSummaryListProps {
  plan: TripPlan
  selectedRouteId: string
  onSelect: (routeId: string) => void
}

export const RouteSummaryList = memo(function RouteSummaryList({
  plan,
  selectedRouteId,
  onSelect,
}: RouteSummaryListProps) {
  const { recommendation, routes } = plan
  const routeIds = useMemo(() => routes.map((route) => route.id), [routes])
  const rankedRoutes = useMemo(
    () =>
      recommendation.ranked_route_ids.flatMap((id) => routes.filter((route) => route.id === id)),
    [recommendation.ranked_route_ids, routes],
  )

  return (
    <ol className={styles.list}>
      {rankedRoutes.map((route, index) => (
        <RouteSummaryCard
          key={route.id}
          route={route}
          name={routeName(route.id, routeIds)}
          rank={index + 1}
          selected={route.id === selectedRouteId}
          recommendationReason={route.id === recommendation.route_id ? recommendation.reason : null}
          onSelect={onSelect}
        />
      ))}
    </ol>
  )
})
