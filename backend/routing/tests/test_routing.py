from collections.abc import Callable, Sequence
from itertools import pairwise
from typing import Any

import httpx
import pytest
from pytest_django import Settings

from routing.domain import Coordinate
from routing.geo import haversine_miles
from routing.services.http import ProviderError, ProviderRateLimitError
from routing.services.routing import METERS_PER_MILE, get_route_options

Installer = Callable[[Callable[[httpx.Request], httpx.Response]], None]

ORIGIN = Coordinate(lat=32.0, lon=-97.0)
DESTINATION = Coordinate(lat=35.0, lon=-97.0)
EAST_DETOUR = Coordinate(lat=33.5, lon=-96.6)
WEST_DETOUR = Coordinate(lat=33.5, lon=-97.4)
METERS_PER_SECOND_AT_60_MPH = 26.8224
POINTS_PER_LEG = 20


@pytest.fixture(autouse=True)
def graphhopper_key(settings: Settings) -> None:
    settings.GRAPHHOPPER_API_KEY = "test-key"


def interpolate(waypoints: Sequence[Coordinate]) -> list[Coordinate]:
    points = [waypoints[0]]
    for start, end in pairwise(waypoints):
        for step in range(1, POINTS_PER_LEG + 1):
            fraction = step / POINTS_PER_LEG
            points.append(
                Coordinate(
                    lat=start.lat + (end.lat - start.lat) * fraction,
                    lon=start.lon + (end.lon - start.lon) * fraction,
                )
            )
    return points


def graphhopper_path(waypoints: Sequence[Coordinate]) -> dict[str, Any]:
    points = interpolate(waypoints)
    segment_meters = [haversine_miles(a, b) * METERS_PER_MILE for a, b in pairwise(points)]
    segment_ms = [meters / METERS_PER_SECOND_AT_60_MPH * 1000 for meters in segment_meters]
    return {
        "distance": sum(segment_meters),
        "time": sum(segment_ms),
        "points": {"coordinates": [[point.lon, point.lat] for point in points]},
        "details": {
            "distance": [[index, index + 1, value] for index, value in enumerate(segment_meters)],
            "time": [[index, index + 1, value] for index, value in enumerate(segment_ms)],
        },
    }


def graphhopper_handler(
    alternatives: Sequence[dict[str, Any]],
    via_path: Callable[[Coordinate], dict[str, Any] | None] | None = None,
    calls: list[httpx.Request] | None = None,
) -> Callable[[httpx.Request], httpx.Response]:
    def handler(request: httpx.Request) -> httpx.Response:
        if calls is not None:
            calls.append(request)
        if request.url.params.get("algorithm") == "alternative_route":
            return httpx.Response(200, json={"paths": list(alternatives)})
        if via_path is None:
            return httpx.Response(400, json={"message": "Cannot find point"})
        lat, lon = map(float, request.url.params.get_list("point")[1].split(","))
        path = via_path(Coordinate(lat=lat, lon=lon))
        return httpx.Response(200, json={"paths": [path] if path else []})

    return handler


def test_returns_three_provider_alternatives_without_fallback(mock_provider: Installer) -> None:
    calls: list[httpx.Request] = []
    alternatives = [
        graphhopper_path([ORIGIN, DESTINATION]),
        graphhopper_path([ORIGIN, EAST_DETOUR, DESTINATION]),
        graphhopper_path([ORIGIN, WEST_DETOUR, DESTINATION]),
    ]
    mock_provider(graphhopper_handler(alternatives, calls=calls))

    routes = get_route_options(ORIGIN, DESTINATION)

    assert [route.id for route in routes] == ["route-1", "route-2", "route-3"]
    assert len(calls) == 1
    assert calls[0].url.params["key"] == "test-key"


def test_route_is_normalized_to_miles_and_seconds(mock_provider: Installer) -> None:
    mock_provider(graphhopper_handler([graphhopper_path([ORIGIN, DESTINATION])]))

    route = get_route_options(ORIGIN, DESTINATION)[0]

    assert route.coordinates[0] == ORIGIN
    assert route.coordinates[-1] == DESTINATION
    assert route.distance_miles == pytest.approx(haversine_miles(ORIGIN, DESTINATION))
    assert route.duration_seconds == pytest.approx(route.distance_miles / 60 * 3600)
    assert route.cumulative_miles[0] == 0
    assert route.cumulative_miles[-1] == pytest.approx(route.distance_miles)
    assert route.cumulative_seconds[-1] == pytest.approx(route.duration_seconds)
    assert list(route.cumulative_seconds) == sorted(route.cumulative_seconds)


def test_detail_interval_spanning_several_points_is_split_by_length(
    mock_provider: Installer,
) -> None:
    middle = Coordinate(lat=33.0, lon=-97.0)
    end = Coordinate(lat=35.0, lon=-97.0)
    path = {
        "distance": 30_000.0,
        "time": 3_000_000.0,
        "points": {"coordinates": [[p.lon, p.lat] for p in (ORIGIN, middle, end)]},
        "details": {"distance": [[0, 2, 30_000.0]], "time": [[0, 2, 3_000_000.0]]},
    }
    mock_provider(graphhopper_handler([path]))

    route = get_route_options(ORIGIN, end)[0]

    assert route.cumulative_seconds[1] == pytest.approx(1000, rel=0.01)
    assert route.cumulative_seconds[2] == pytest.approx(3000)
    assert route.cumulative_miles[2] == pytest.approx(30_000 / METERS_PER_MILE)


def test_fallback_adds_via_routes_when_provider_returns_one(mock_provider: Installer) -> None:
    mock_provider(
        graphhopper_handler(
            [graphhopper_path([ORIGIN, DESTINATION])],
            via_path=lambda via: graphhopper_path([ORIGIN, via, DESTINATION]),
        )
    )

    routes = get_route_options(ORIGIN, DESTINATION)

    assert len(routes) == 3
    assert [route.id for route in routes] == ["route-1", "route-2", "route-3"]
    first_midpoint_lons = {route.coordinates[len(route.coordinates) // 2].lon for route in routes}
    assert len(first_midpoint_lons) == 3


def test_fallback_rejects_duplicate_routes(mock_provider: Installer) -> None:
    main = graphhopper_path([ORIGIN, DESTINATION])
    mock_provider(graphhopper_handler([main], via_path=lambda via: main))

    routes = get_route_options(ORIGIN, DESTINATION)

    assert len(routes) == 1


def test_fallback_rejects_long_detours(mock_provider: Installer) -> None:
    far_away = Coordinate(lat=33.5, lon=-90.0)
    mock_provider(
        graphhopper_handler(
            [graphhopper_path([ORIGIN, DESTINATION])],
            via_path=lambda via: graphhopper_path([ORIGIN, far_away, DESTINATION]),
        )
    )

    routes = get_route_options(ORIGIN, DESTINATION)

    assert len(routes) == 1


def test_fallback_skips_unreachable_via_points(mock_provider: Installer) -> None:
    mock_provider(graphhopper_handler([graphhopper_path([ORIGIN, DESTINATION])]))

    routes = get_route_options(ORIGIN, DESTINATION)

    assert len(routes) == 1


def test_route_options_are_cached(mock_provider: Installer) -> None:
    calls: list[httpx.Request] = []
    alternatives = [
        graphhopper_path([ORIGIN, DESTINATION]),
        graphhopper_path([ORIGIN, EAST_DETOUR, DESTINATION]),
        graphhopper_path([ORIGIN, WEST_DETOUR, DESTINATION]),
    ]
    mock_provider(graphhopper_handler(alternatives, calls=calls))

    get_route_options(ORIGIN, DESTINATION)
    get_route_options(ORIGIN, DESTINATION)

    assert len(calls) == 1


def test_raises_when_no_route_found(mock_provider: Installer) -> None:
    mock_provider(graphhopper_handler([]))

    with pytest.raises(ProviderError, match="found no route"):
        get_route_options(ORIGIN, DESTINATION)


def test_raises_when_key_missing(settings: Settings) -> None:
    settings.GRAPHHOPPER_API_KEY = ""

    with pytest.raises(ProviderError, match="API key is not configured"):
        get_route_options(ORIGIN, DESTINATION)


def test_fallback_stops_after_rate_limit(mock_provider: Installer) -> None:
    calls: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        if request.url.params.get("algorithm") == "alternative_route":
            return httpx.Response(200, json={"paths": [graphhopper_path([ORIGIN, DESTINATION])]})
        return httpx.Response(429, json={"message": "Minutely API limit violated"})

    mock_provider(handler)

    routes = get_route_options(ORIGIN, DESTINATION)

    assert len(routes) == 1
    assert len(calls) == 2


def test_rate_limit_on_main_request_is_raised(mock_provider: Installer) -> None:
    mock_provider(lambda request: httpx.Response(429))

    with pytest.raises(ProviderRateLimitError):
        get_route_options(ORIGIN, DESTINATION)


def test_provider_errors_do_not_expose_api_key(mock_provider: Installer) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("connection refused", request=request)

    mock_provider(handler)

    with pytest.raises(ProviderError) as error:
        get_route_options(ORIGIN, DESTINATION)

    assert "test-key" not in str(error.value)
    assert error.value.__cause__ is None
    assert error.value.__suppress_context__ is True
