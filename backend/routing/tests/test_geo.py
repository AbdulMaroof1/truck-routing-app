import pytest

from routing.domain import Coordinate
from routing.geo import (
    destination_point,
    downsample,
    haversine_miles,
    initial_bearing_degrees,
    simplify,
    snap_to_grid,
)

DALLAS = Coordinate(lat=32.7767, lon=-96.7970)
FORT_WORTH = Coordinate(lat=32.7555, lon=-97.3308)


def test_haversine_miles_between_known_cities() -> None:
    assert haversine_miles(DALLAS, FORT_WORTH) == pytest.approx(31.0, abs=0.5)


def test_haversine_miles_same_point_is_zero() -> None:
    assert haversine_miles(DALLAS, DALLAS) == 0


@pytest.mark.parametrize(
    ("end", "expected"),
    [
        (Coordinate(lat=1, lon=0), 0),
        (Coordinate(lat=0, lon=1), 90),
        (Coordinate(lat=-1, lon=0), 180),
        (Coordinate(lat=0, lon=-1), 270),
    ],
)
def test_initial_bearing_degrees(end: Coordinate, expected: float) -> None:
    assert initial_bearing_degrees(Coordinate(lat=0, lon=0), end) == pytest.approx(expected)


def test_destination_point_round_trip() -> None:
    target = destination_point(DALLAS, bearing_degrees=45, distance_miles=100)

    assert haversine_miles(DALLAS, target) == pytest.approx(100, rel=1e-6)
    assert initial_bearing_degrees(DALLAS, target) == pytest.approx(45, abs=0.01)


def test_downsample_keeps_endpoints() -> None:
    points = [Coordinate(lat=index, lon=0) for index in range(100)]

    sampled = downsample(points, 10)

    assert len(sampled) == 10
    assert sampled[0] == points[0]
    assert sampled[-1] == points[-1]


def test_downsample_returns_all_when_short() -> None:
    points = [Coordinate(lat=index, lon=0) for index in range(5)]

    assert downsample(points, 10) == points


def test_simplify_collapses_straight_line() -> None:
    line = [Coordinate(lat=index * 0.1, lon=index * 0.1) for index in range(50)]

    assert simplify(line, 0.0001) == [line[0], line[-1]]


def test_simplify_keeps_corners() -> None:
    corner = Coordinate(lat=1, lon=0)
    points = [
        Coordinate(lat=0, lon=0),
        Coordinate(lat=0.5, lon=0),
        corner,
        Coordinate(lat=1, lon=1),
    ]

    assert simplify(points, 0.01) == [points[0], corner, points[-1]]


def test_snap_to_grid() -> None:
    assert snap_to_grid(Coordinate(lat=32.7767, lon=-96.7970), 0.25) == Coordinate(
        lat=32.75, lon=-96.75
    )
