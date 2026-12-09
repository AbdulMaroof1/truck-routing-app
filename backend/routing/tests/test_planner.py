from collections.abc import Callable
from datetime import timedelta
from typing import Any

import httpx
import pytest
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APIClient

from routing.domain import Coordinate, Place, RecommendationReason, RiskLevel, Route, TripRequest
from routing.services import heatmap as heatmap_service
from routing.services import planner
from routing.services.heatmap import FORECAST_HOURS, build_heatmap, corridor_points
from routing.services.planner import plan_trip
from routing.tests.factories import make_route, open_meteo_handler

Installer = Callable[[Callable[[httpx.Request], httpx.Response]], None]

ORIGIN = Coordinate(lat=32.0, lon=-97.0)
DESTINATION = Coordinate(lat=34.0, lon=-97.0)
WEST_VIA = Coordinate(lat=33.0, lon=-97.6)
EAST_VIA = Coordinate(lat=33.0, lon=-96.4)
STORM_EAST_OF_LON = -96.7


def storm_in_east(lat: float, lon: float, hour: int) -> tuple[float, float, float]:
    return (50.0 if lon > STORM_EAST_OF_LON else 8.0), 0.0, 0.0


def two_routes() -> list[Route]:
    return [
        make_route([ORIGIN, EAST_VIA, DESTINATION], route_id="route-1"),
        make_route([ORIGIN, WEST_VIA, DESTINATION], route_id="route-2", mph=55),
    ]


@pytest.fixture
def fake_routes(monkeypatch: pytest.MonkeyPatch) -> None:
    def get_route_options(origin: Coordinate, destination: Coordinate) -> list[Route]:
        return two_routes()

    monkeypatch.setattr(planner, "get_route_options", get_route_options)
    monkeypatch.setattr(heatmap_service, "get_route_options", get_route_options)


def make_request(load_lb: float = 20_000, interval_miles: int = 25) -> TripRequest:
    return TripRequest(
        origin=Place(label="Origin", coordinate=ORIGIN),
        destination=Place(label="Destination", coordinate=DESTINATION),
        departure=timezone.now() + timedelta(hours=1),
        load_lb=load_lb,
        interval_miles=interval_miles,
    )


def request_body(**overrides: Any) -> dict[str, Any]:
    body: dict[str, Any] = {
        "origin": {"label": "Origin", "lat": ORIGIN.lat, "lon": ORIGIN.lon},
        "destination": {"label": "Destination", "lat": DESTINATION.lat, "lon": DESTINATION.lon},
        "departure_time": (timezone.now() + timedelta(hours=1)).isoformat(),
        "load_lb": 20_000,
        "checkpoint_interval_miles": 25,
    }
    return body | overrides


@pytest.mark.usefixtures("fake_routes")
def test_plan_trip_recommends_route_avoiding_storm(mock_provider: Installer) -> None:
    mock_provider(open_meteo_handler(storm_in_east))

    plan = plan_trip(make_request())

    assert plan.recommendation.route_id == "route-2"
    assert plan.recommendation.reason == RecommendationReason.FEWEST_SEVERE_MILES
    stormy = next(route for route in plan.routes if route.route.id == "route-1")
    assert stormy.summary.miles_at(RiskLevel.SEVERE) > 0


@pytest.mark.usefixtures("fake_routes")
def test_plan_trip_applies_load_rules(mock_provider: Installer) -> None:
    mock_provider(open_meteo_handler(storm_in_east))

    plan = plan_trip(make_request(load_lb=35_000))

    stormy = next(route for route in plan.routes if route.route.id == "route-1")
    assert stormy.summary.miles_at(RiskLevel.NO_TRAVEL) > 0
    assert stormy.summary.travelable is False
    assert any(checkpoint.risk.load_adjusted for checkpoint in stormy.checkpoints)


@pytest.mark.usefixtures("fake_routes")
def test_plan_trip_samples_weather_at_checkpoint_eta(mock_provider: Installer) -> None:
    mock_provider(open_meteo_handler(lambda lat, lon, hour: (float(hour), 0.0, 0.0)))
    request = make_request(interval_miles=10)

    plan = plan_trip(request)

    checkpoints = plan.routes[0].checkpoints
    forecast_start = checkpoints[0].position.eta.replace(hour=0, minute=0, second=0, microsecond=0)
    for checkpoint in checkpoints:
        hours_from_start = (checkpoint.position.eta - forecast_start).total_seconds() / 3600
        assert checkpoint.weather.wind_mph == round(hours_from_start)


@pytest.mark.usefixtures("fake_routes")
def test_plan_endpoint_returns_routes_checkpoints_and_segments(mock_provider: Installer) -> None:
    mock_provider(open_meteo_handler(storm_in_east))

    response = APIClient().post(reverse("trip-plan"), request_body(), format="json")

    assert response.status_code == 200
    body = response.json()
    assert body["recommendation"]["route_id"] == "route-2"
    route = body["routes"][0]
    assert set(route) == {
        "id",
        "distance_miles",
        "duration_seconds",
        "summary",
        "segments",
        "checkpoints",
    }
    assert len(route["segments"]) == len(route["checkpoints"]) - 1
    assert route["checkpoints"][0]["risk"]["level"] in {level.name for level in RiskLevel}
    assert route["segments"][0]["coordinates"][0] == [ORIGIN.lon, ORIGIN.lat]


@pytest.mark.parametrize(
    ("overrides", "field"),
    [
        ({"checkpoint_interval_miles": 15}, "checkpoint_interval_miles"),
        ({"load_lb": -1}, "load_lb"),
        ({"departure_time": "2020-01-01T00:00:00Z"}, "departure_time"),
        ({"departure_time": (timezone.now() + timedelta(days=30)).isoformat()}, "departure_time"),
        (
            {"destination": {"label": "Same", "lat": ORIGIN.lat, "lon": ORIGIN.lon}},
            "non_field_errors",
        ),
        ({"origin": {"label": "Bad", "lat": 120, "lon": 0}}, "origin"),
    ],
)
def test_plan_endpoint_validates_input(overrides: dict[str, Any], field: str) -> None:
    response = APIClient().post(reverse("trip-plan"), request_body(**overrides), format="json")

    assert response.status_code == 400
    assert field in response.json()


@pytest.mark.usefixtures("fake_routes")
def test_build_heatmap_has_frame_per_hour(mock_provider: Installer) -> None:
    mock_provider(open_meteo_handler(storm_in_east))
    request = make_request()

    heatmap = build_heatmap(ORIGIN, DESTINATION, request.departure, request.load_lb)

    assert len(heatmap.frames) == FORECAST_HOURS + 1
    assert all(len(frame) == len(heatmap.points) for frame in heatmap.frames)
    assert heatmap.start.minute == 0
    east_index = next(
        index for index, point in enumerate(heatmap.points) if point.lon > STORM_EAST_OF_LON
    )
    assert heatmap.frames[0][east_index] == pytest.approx(3.5)


@pytest.mark.usefixtures("fake_routes")
def test_heatmap_endpoint(mock_provider: Installer) -> None:
    mock_provider(open_meteo_handler())

    response = APIClient().post(reverse("trip-heatmap"), request_body(), format="json")

    assert response.status_code == 200
    body = response.json()
    assert len(body["frames"]) == FORECAST_HOURS + 1
    assert len(body["frames"][0]) == len(body["points"])


def test_corridor_points_spread_across_route() -> None:
    route = make_route([ORIGIN, DESTINATION])

    points = corridor_points([route])

    longitudes = {point.lon for point in points}
    assert len(longitudes) >= 3
    assert min(longitudes) < ORIGIN.lon < max(longitudes)
    assert len(points) == len(set(points))
