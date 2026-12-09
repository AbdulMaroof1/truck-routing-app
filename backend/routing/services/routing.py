from bisect import bisect_left
from collections.abc import Sequence
from dataclasses import replace
from typing import Any

from django.conf import settings

from routing.domain import Coordinate, Route
from routing.geo import destination_point, downsample, haversine_miles, initial_bearing_degrees
from routing.services.caching import get_or_compute, make_cache_key
from routing.services.http import (
    ProviderError,
    ProviderRateLimitError,
    QueryParams,
    get_json,
)

PROVIDER = "GraphHopper"
GRAPHHOPPER_ROUTE_URL = "https://graphhopper.com/api/1/route"
METERS_PER_MILE = 1609.344
MILLISECONDS_PER_SECOND = 1000

ROUTE_OPTION_COUNT = 3
ROUTE_CACHE_SECONDS = 10 * 60
COORDINATE_CACHE_PRECISION = 4

ALTERNATIVE_ROUTE_PARAMS: QueryParams = (
    ("algorithm", "alternative_route"),
    ("alternative_route.max_paths", str(ROUTE_OPTION_COUNT)),
    ("alternative_route.max_weight_factor", "2"),
    ("alternative_route.max_share_factor", "0.8"),
)

VIA_OFFSET_FRACTIONS = (0.12, -0.12, 0.25, -0.25)
MAX_DETOUR_RATIO = 1.5
OVERLAP_CANDIDATE_SAMPLES = 100
OVERLAP_REFERENCE_SAMPLES = 300
OVERLAP_MIN_TOLERANCE_MILES = 1.5
DUPLICATE_OVERLAP_RATIO = 0.8


def get_route_options(origin: Coordinate, destination: Coordinate) -> list[Route]:
    key = make_cache_key(
        "routes",
        round(origin.lat, COORDINATE_CACHE_PRECISION),
        round(origin.lon, COORDINATE_CACHE_PRECISION),
        round(destination.lat, COORDINATE_CACHE_PRECISION),
        round(destination.lon, COORDINATE_CACHE_PRECISION),
    )
    return get_or_compute(key, ROUTE_CACHE_SECONDS, lambda: _build_options(origin, destination))


def _build_options(origin: Coordinate, destination: Coordinate) -> list[Route]:
    paths = _request_paths([origin, destination], ALTERNATIVE_ROUTE_PARAMS)
    if not paths:
        raise ProviderError(f"{PROVIDER} found no route between these locations.")

    routes = [_parse_path(path) for path in paths[:ROUTE_OPTION_COUNT]]
    if len(routes) < ROUTE_OPTION_COUNT:
        routes = _add_via_routes(routes, origin, destination)

    return [replace(route, id=f"route-{index}") for index, route in enumerate(routes, start=1)]


def _request_paths(points: Sequence[Coordinate], extra_params: QueryParams) -> list[dict[str, Any]]:
    if not settings.GRAPHHOPPER_API_KEY:
        raise ProviderError(f"{PROVIDER} API key is not configured.")

    params = [
        *(("point", f"{point.lat},{point.lon}") for point in points),
        ("profile", "car"),
        ("points_encoded", "false"),
        ("instructions", "false"),
        ("details", "time"),
        ("details", "distance"),
        ("key", settings.GRAPHHOPPER_API_KEY),
        *extra_params,
    ]
    return get_json(PROVIDER, GRAPHHOPPER_ROUTE_URL, params).get("paths", [])


def _parse_path(path: dict[str, Any]) -> Route:
    coordinates = tuple(
        Coordinate(lat=position[1], lon=position[0]) for position in path["points"]["coordinates"]
    )
    details = path["details"]
    return Route(
        id="",
        distance_miles=path["distance"] / METERS_PER_MILE,
        duration_seconds=path["time"] / MILLISECONDS_PER_SECOND,
        coordinates=coordinates,
        cumulative_miles=_accumulate(coordinates, details["distance"], 1 / METERS_PER_MILE),
        cumulative_seconds=_accumulate(coordinates, details["time"], 1 / MILLISECONDS_PER_SECOND),
    )


def _accumulate(
    coordinates: Sequence[Coordinate],
    intervals: Sequence[Sequence[float]],
    scale: float,
) -> tuple[float, ...]:
    totals = [0.0] * len(coordinates)
    running = 0.0
    filled_to = 0

    for start, end, value in intervals:
        start, end = int(start), int(end)
        lengths = [haversine_miles(coordinates[i], coordinates[i + 1]) for i in range(start, end)]
        span = sum(lengths)
        for offset, length in enumerate(lengths):
            share = length / span if span > 0 else 1 / len(lengths)
            running += value * scale * share
            totals[start + offset + 1] = running
        filled_to = max(filled_to, end)

    for index in range(filled_to + 1, len(totals)):
        totals[index] = running
    return tuple(totals)


def _add_via_routes(
    routes: list[Route],
    origin: Coordinate,
    destination: Coordinate,
) -> list[Route]:
    main = routes[0]
    accepted = list(routes)

    for via in _via_candidates(main, origin, destination):
        if len(accepted) == ROUTE_OPTION_COUNT:
            break
        try:
            candidate = _fetch_via_route(origin, via, destination)
        except ProviderRateLimitError:
            break
        if candidate is None or candidate.distance_miles > main.distance_miles * MAX_DETOUR_RATIO:
            continue
        if any(_is_duplicate(candidate, existing) for existing in accepted):
            continue
        accepted.append(candidate)
    return accepted


def _via_candidates(main: Route, origin: Coordinate, destination: Coordinate) -> list[Coordinate]:
    midpoint = _point_at_mile(main, main.distance_miles / 2)
    bearing = initial_bearing_degrees(origin, destination)
    trip_miles = haversine_miles(origin, destination)
    return [
        destination_point(
            midpoint, bearing + (90 if fraction > 0 else -90), trip_miles * abs(fraction)
        )
        for fraction in VIA_OFFSET_FRACTIONS
    ]


def _point_at_mile(route: Route, mile: float) -> Coordinate:
    index = min(bisect_left(route.cumulative_miles, mile), len(route.coordinates) - 1)
    return route.coordinates[index]


def _fetch_via_route(origin: Coordinate, via: Coordinate, destination: Coordinate) -> Route | None:
    try:
        paths = _request_paths([origin, via, destination], [("pass_through", "true")])
    except ProviderRateLimitError:
        raise
    except ProviderError:
        return None
    return _parse_path(paths[0]) if paths else None


def _is_duplicate(candidate: Route, reference: Route) -> bool:
    candidate_points = downsample(candidate.coordinates, OVERLAP_CANDIDATE_SAMPLES)
    reference_points = downsample(reference.coordinates, OVERLAP_REFERENCE_SAMPLES)
    tolerance = max(
        OVERLAP_MIN_TOLERANCE_MILES,
        reference.distance_miles / OVERLAP_REFERENCE_SAMPLES,
    )
    overlapping = sum(
        1
        for point in candidate_points
        if any(haversine_miles(point, other) <= tolerance for other in reference_points)
    )
    return overlapping / len(candidate_points) >= DUPLICATE_OVERLAP_RATIO
