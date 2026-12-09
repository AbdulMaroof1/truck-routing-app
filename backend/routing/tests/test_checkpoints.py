from datetime import UTC, datetime, timedelta

import pytest

from routing.domain import Coordinate, Route
from routing.services.checkpoints import (
    build_checkpoints,
    checkpoint_miles,
    point_at_mile,
    seconds_at_mile,
    slice_route,
)
from routing.tests.factories import make_route, straight_route

DEPARTURE = datetime(2026, 12, 10, 8, 0, tzinfo=UTC)
START = Coordinate(lat=30.0, lon=-97.0)
END = Coordinate(lat=31.5, lon=-97.0)


@pytest.mark.parametrize(
    ("total", "interval", "expected"),
    [
        (100, 25, [0, 25, 50, 75, 100]),
        (60, 25, [0, 25, 50, 60]),
        (8, 10, [0, 8]),
        (50.02, 25, [0, 25, 50]),
    ],
)
def test_checkpoint_miles(total: float, interval: float, expected: list[float]) -> None:
    assert checkpoint_miles(total, interval) == expected


def test_build_checkpoints_includes_origin_and_destination() -> None:
    route = straight_route(START, END, steps=30)

    checkpoints = build_checkpoints(route, 25, DEPARTURE)

    assert checkpoints[0].coordinate == START
    assert checkpoints[0].eta == DEPARTURE
    assert checkpoints[-1].mile == pytest.approx(route.distance_miles)
    assert checkpoints[-1].coordinate.lat == pytest.approx(END.lat)
    assert [checkpoint.mile for checkpoint in checkpoints[:-1]] == [0, 25, 50, 75, 100]


def test_build_checkpoints_eta_follows_route_speed() -> None:
    route = straight_route(START, END, steps=30, mph=50)

    checkpoints = build_checkpoints(route, 10, DEPARTURE)

    assert checkpoints[1].eta - DEPARTURE == pytest.approx(
        timedelta(minutes=12), abs=timedelta(seconds=1)
    )
    assert checkpoints[-1].eta - DEPARTURE == pytest.approx(
        timedelta(seconds=route.duration_seconds), abs=timedelta(seconds=1)
    )


def test_eta_uses_uneven_speeds_along_route() -> None:
    route = Route(
        id="route-1",
        distance_miles=100,
        duration_seconds=7200,
        coordinates=(START, Coordinate(lat=30.7, lon=-97.0), END),
        cumulative_miles=(0, 50, 100),
        cumulative_seconds=(0, 2400, 7200),
    )

    assert seconds_at_mile(route, 25) == pytest.approx(1200)
    assert seconds_at_mile(route, 75) == pytest.approx(4800)


def test_point_at_mile_interpolates_between_coordinates() -> None:
    route = make_route([START, END])

    midpoint = point_at_mile(route, route.distance_miles / 2)

    assert midpoint.lat == pytest.approx(30.75)
    assert midpoint.lon == pytest.approx(-97.0)


def test_point_at_mile_clamps_beyond_route_end() -> None:
    route = make_route([START, END])

    assert point_at_mile(route, route.distance_miles + 10) == END


def test_slice_route_keeps_interior_points() -> None:
    route = straight_route(START, END, steps=10)
    step_miles = route.cumulative_miles[1]

    sliced = slice_route(route, step_miles * 2.5, step_miles * 5.5)

    assert len(sliced) == 5
    assert sliced[1:-1] == list(route.coordinates[3:6])


def test_build_checkpoints_rejects_non_positive_interval() -> None:
    with pytest.raises(ValueError, match="positive"):
        build_checkpoints(make_route([START, END]), 0, DEPARTURE)
