import pytest

from routing.domain import CheckpointRisk, RecommendationReason, RiskLevel, RouteSummary
from routing.services.recommend import recommend_route, summarize_route

HOUR = 3600


def make_summary(
    route_id: str,
    *,
    no_travel: float = 0,
    severe: float = 0,
    high: float = 0,
    average_risk: float = 0,
    duration_seconds: float = 5 * HOUR,
) -> RouteSummary:
    return RouteSummary(
        route_id=route_id,
        distance_miles=300,
        duration_seconds=duration_seconds,
        miles_by_level={
            RiskLevel.NO_TRAVEL: no_travel,
            RiskLevel.SEVERE: severe,
            RiskLevel.HIGH: high,
        },
        average_risk=average_risk,
    )


def test_summarize_route_segment_takes_worse_end() -> None:
    checkpoints = [
        CheckpointRisk(mile=0, level=RiskLevel.LOW),
        CheckpointRisk(mile=25, level=RiskLevel.HIGH),
        CheckpointRisk(mile=50, level=RiskLevel.LOW),
        CheckpointRisk(mile=60, level=RiskLevel.LOW),
    ]

    summary = summarize_route("a", checkpoints, duration_seconds=HOUR)

    assert summary.distance_miles == 60
    assert summary.miles_at(RiskLevel.HIGH) == 50
    assert summary.miles_at(RiskLevel.LOW) == 10
    assert summary.miles_at(RiskLevel.SEVERE) == 0
    assert summary.duration_seconds == HOUR


def test_summarize_route_average_risk_is_weighted_by_miles() -> None:
    checkpoints = [
        CheckpointRisk(mile=0, level=RiskLevel.LOW),
        CheckpointRisk(mile=90, level=RiskLevel.LOW),
        CheckpointRisk(mile=100, level=RiskLevel.SEVERE),
    ]

    summary = summarize_route("a", checkpoints, duration_seconds=HOUR)

    assert summary.average_risk == pytest.approx(0.3)


def test_summarize_route_marks_no_travel_route() -> None:
    checkpoints = [
        CheckpointRisk(mile=0, level=RiskLevel.LOW),
        CheckpointRisk(mile=10, level=RiskLevel.NO_TRAVEL),
    ]

    summary = summarize_route("a", checkpoints, duration_seconds=HOUR)

    assert summary.miles_at(RiskLevel.NO_TRAVEL) == 10
    assert summary.travelable is False


def test_summarize_route_single_checkpoint() -> None:
    summary = summarize_route("a", [CheckpointRisk(mile=0, level=RiskLevel.HIGH)], 0)

    assert summary.distance_miles == 0
    assert summary.average_risk == RiskLevel.HIGH


def test_summarize_route_rejects_empty_checkpoints() -> None:
    with pytest.raises(ValueError, match="at least one checkpoint"):
        summarize_route("a", [], duration_seconds=HOUR)


def test_summarize_route_rejects_unordered_checkpoints() -> None:
    checkpoints = [
        CheckpointRisk(mile=10, level=RiskLevel.LOW),
        CheckpointRisk(mile=5, level=RiskLevel.LOW),
    ]

    with pytest.raises(ValueError, match="ordered by mile"):
        summarize_route("a", checkpoints, duration_seconds=HOUR)


def test_recommend_prefers_fewest_no_travel_miles() -> None:
    blocked = make_summary("blocked", no_travel=5)
    severe = make_summary("severe", severe=100, high=100, average_risk=3)

    recommendation = recommend_route([blocked, severe])

    assert recommendation.route_id == "severe"
    assert recommendation.reason == RecommendationReason.FEWEST_NO_TRAVEL_MILES


def test_recommend_prefers_fewest_severe_miles() -> None:
    more_severe = make_summary("a", severe=20, duration_seconds=4 * HOUR)
    less_severe = make_summary("b", severe=10, high=200, average_risk=2)

    recommendation = recommend_route([more_severe, less_severe])

    assert recommendation.route_id == "b"
    assert recommendation.reason == RecommendationReason.FEWEST_SEVERE_MILES


def test_recommend_prefers_fewest_high_miles_when_severe_ties() -> None:
    more_high = make_summary("a", severe=10, high=50)
    less_high = make_summary("b", severe=10, high=30, average_risk=1.5)

    recommendation = recommend_route([more_high, less_high])

    assert recommendation.route_id == "b"
    assert recommendation.reason == RecommendationReason.FEWEST_HIGH_MILES


def test_recommend_prefers_lowest_average_risk_when_miles_tie() -> None:
    riskier = make_summary("a", high=30, average_risk=1.2, duration_seconds=4 * HOUR)
    calmer = make_summary("b", high=30, average_risk=0.8)

    recommendation = recommend_route([riskier, calmer])

    assert recommendation.route_id == "b"
    assert recommendation.reason == RecommendationReason.LOWEST_AVERAGE_RISK


def test_recommend_prefers_shortest_duration_when_risk_ties() -> None:
    slower = make_summary("a", average_risk=0.5, duration_seconds=6 * HOUR)
    faster = make_summary("b", average_risk=0.5, duration_seconds=5 * HOUR)

    recommendation = recommend_route([slower, faster])

    assert recommendation.route_id == "b"
    assert recommendation.reason == RecommendationReason.SHORTEST_DURATION


def test_recommend_ignores_differences_below_rounding_precision() -> None:
    slightly_more = make_summary("a", severe=12.04, duration_seconds=4 * HOUR)
    slightly_less = make_summary("b", severe=12.0, duration_seconds=5 * HOUR)

    recommendation = recommend_route([slightly_less, slightly_more])

    assert recommendation.route_id == "a"
    assert recommendation.reason == RecommendationReason.SHORTEST_DURATION


def test_recommend_returns_full_ranking() -> None:
    routes = [
        make_summary("worst", severe=30),
        make_summary("best"),
        make_summary("middle", severe=10),
    ]

    recommendation = recommend_route(routes)

    assert recommendation.ranked_route_ids == ("best", "middle", "worst")


def test_recommend_keeps_input_order_on_full_tie() -> None:
    recommendation = recommend_route([make_summary("first"), make_summary("second")])

    assert recommendation.route_id == "first"
    assert recommendation.reason == RecommendationReason.TIED


def test_recommend_single_route() -> None:
    recommendation = recommend_route([make_summary("only")])

    assert recommendation.route_id == "only"
    assert recommendation.reason == RecommendationReason.ONLY_ROUTE


def test_recommend_rejects_empty_input() -> None:
    with pytest.raises(ValueError, match="At least one route"):
        recommend_route([])
