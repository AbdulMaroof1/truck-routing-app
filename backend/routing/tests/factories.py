from collections.abc import Callable, Sequence
from datetime import UTC, date, datetime
from itertools import pairwise

import httpx

from routing.domain import Coordinate, Route
from routing.geo import haversine_miles

SECONDS_PER_HOUR = 3600


def make_route(
    waypoints: Sequence[Coordinate],
    *,
    mph: float = 60,
    route_id: str = "route-1",
) -> Route:
    cumulative_miles = [0.0]
    for start, end in pairwise(waypoints):
        cumulative_miles.append(cumulative_miles[-1] + haversine_miles(start, end))
    cumulative_seconds = [miles / mph * SECONDS_PER_HOUR for miles in cumulative_miles]
    return Route(
        id=route_id,
        distance_miles=cumulative_miles[-1],
        duration_seconds=cumulative_seconds[-1],
        coordinates=tuple(waypoints),
        cumulative_miles=tuple(cumulative_miles),
        cumulative_seconds=tuple(cumulative_seconds),
    )


def straight_route(start: Coordinate, end: Coordinate, steps: int, **kwargs: object) -> Route:
    waypoints = [
        Coordinate(
            lat=start.lat + (end.lat - start.lat) * index / steps,
            lon=start.lon + (end.lon - start.lon) * index / steps,
        )
        for index in range(steps + 1)
    ]
    return make_route(waypoints, **kwargs)  # type: ignore[arg-type]


WeatherFn = Callable[[float, float, int], tuple[float, float, float]]


def calm_weather(lat: float, lon: float, hour: int) -> tuple[float, float, float]:
    return 5.0, 0.0, 0.0


def open_meteo_handler(
    weather: WeatherFn = calm_weather,
    calls: list[httpx.Request] | None = None,
) -> Callable[[httpx.Request], httpx.Response]:
    def handler(request: httpx.Request) -> httpx.Response:
        if calls is not None:
            calls.append(request)
        params = request.url.params
        lats = [float(value) for value in params["latitude"].split(",")]
        lons = [float(value) for value in params["longitude"].split(",")]
        start = datetime.fromisoformat(params["start_date"]).replace(tzinfo=UTC)
        days = (date.fromisoformat(params["end_date"]) - start.date()).days + 1
        hours = range(days * 24)
        entries = []
        for lat, lon in zip(lats, lons, strict=True):
            values = [weather(lat, lon, hour) for hour in hours]
            entries.append(
                {
                    "hourly": {
                        "time": [int(start.timestamp()) + hour * 3600 for hour in hours],
                        "wind_speed_10m": [value[0] for value in values],
                        "rain": [value[1] for value in values],
                        "snowfall": [value[2] for value in values],
                    }
                }
            )
        return httpx.Response(200, json=entries if len(entries) > 1 else entries[0])

    return handler
