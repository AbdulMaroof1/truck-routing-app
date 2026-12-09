from collections.abc import Callable, Sequence
from itertools import pairwise

from routing.domain import (
    CheckpointRisk,
    Recommendation,
    RecommendationReason,
    RiskLevel,
    RouteSummary,
)

MILES_PRECISION = 1
AVERAGE_RISK_PRECISION = 2

Criterion = tuple[RecommendationReason, Callable[[RouteSummary], float]]


def _rounded_miles(level: RiskLevel) -> Callable[[RouteSummary], float]:
    return lambda summary: round(summary.miles_at(level), MILES_PRECISION)


RANKING_CRITERIA: tuple[Criterion, ...] = (
    (RecommendationReason.FEWEST_NO_TRAVEL_MILES, _rounded_miles(RiskLevel.NO_TRAVEL)),
    (RecommendationReason.FEWEST_SEVERE_MILES, _rounded_miles(RiskLevel.SEVERE)),
    (RecommendationReason.FEWEST_HIGH_MILES, _rounded_miles(RiskLevel.HIGH)),
    (
        RecommendationReason.LOWEST_AVERAGE_RISK,
        lambda summary: round(summary.average_risk, AVERAGE_RISK_PRECISION),
    ),
    (RecommendationReason.SHORTEST_DURATION, lambda summary: summary.duration_seconds),
)


def summarize_route(
    route_id: str,
    checkpoints: Sequence[CheckpointRisk],
    duration_seconds: float,
) -> RouteSummary:
    if not checkpoints:
        raise ValueError("A route needs at least one checkpoint.")

    miles_by_level = dict.fromkeys(RiskLevel, 0.0)
    weighted_risk = 0.0

    for start, end in pairwise(checkpoints):
        segment_miles = end.mile - start.mile
        if segment_miles < 0:
            raise ValueError("Checkpoints must be ordered by mile.")
        segment_level = max(start.level, end.level)
        miles_by_level[segment_level] += segment_miles
        weighted_risk += segment_miles * segment_level

    distance_miles = checkpoints[-1].mile - checkpoints[0].mile
    if distance_miles > 0:
        average_risk = weighted_risk / distance_miles
    else:
        average_risk = float(max(checkpoint.level for checkpoint in checkpoints))

    return RouteSummary(
        route_id=route_id,
        distance_miles=distance_miles,
        duration_seconds=duration_seconds,
        miles_by_level=miles_by_level,
        average_risk=average_risk,
    )


def _ranking_key(summary: RouteSummary) -> tuple[float, ...]:
    return tuple(key(summary) for _, key in RANKING_CRITERIA)


def _deciding_reason(best: RouteSummary, runner_up: RouteSummary) -> RecommendationReason:
    for reason, key in RANKING_CRITERIA:
        if key(best) != key(runner_up):
            return reason
    return RecommendationReason.TIED


def recommend_route(summaries: Sequence[RouteSummary]) -> Recommendation:
    if not summaries:
        raise ValueError("At least one route is required.")

    ranked = sorted(summaries, key=_ranking_key)
    best = ranked[0]

    if len(ranked) == 1:
        reason = RecommendationReason.ONLY_ROUTE
    else:
        reason = _deciding_reason(best, ranked[1])

    return Recommendation(
        route_id=best.route_id,
        reason=reason,
        ranked_route_ids=tuple(summary.route_id for summary in ranked),
    )
