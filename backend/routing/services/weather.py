from collections.abc import Iterable, Sequence
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, date, datetime
from itertools import batched
from typing import Any

from django.core.cache import cache

from routing.domain import Coordinate, HourlyForecast
from routing.services.caching import make_cache_key
from routing.services.http import ProviderError, get_json

PROVIDER = "Open-Meteo"
OPEN_METEO_URL = "https://api.open-meteo.com/v1/forecast"
HOURLY_VARIABLES = ("wind_speed_10m", "rain", "snowfall")

LOCATIONS_PER_REQUEST = 100
MAX_PARALLEL_REQUESTS = 4
FORECAST_CACHE_SECONDS = 30 * 60


def get_forecasts(
    locations: Iterable[Coordinate],
    start: datetime,
    end: datetime,
) -> dict[Coordinate, HourlyForecast]:
    start_date, end_date = _utc_date(start), _utc_date(end)
    unique_locations = list(dict.fromkeys(locations))
    keys = {
        location: make_cache_key("forecast", location.lat, location.lon, start_date, end_date)
        for location in unique_locations
    }

    cached = cache.get_many(keys.values())
    forecasts = {location: cached[key] for location, key in keys.items() if key in cached}
    missing = [location for location in unique_locations if location not in forecasts]
    if not missing:
        return forecasts

    batches = list(batched(missing, LOCATIONS_PER_REQUEST, strict=False))
    with ThreadPoolExecutor(max_workers=min(MAX_PARALLEL_REQUESTS, len(batches))) as pool:
        results = pool.map(lambda batch: _fetch_batch(batch, start_date, end_date), batches)
        fetched = {location: forecast for batch in results for location, forecast in batch}

    cache.set_many(
        {keys[location]: forecast for location, forecast in fetched.items()}, FORECAST_CACHE_SECONDS
    )
    return forecasts | fetched


def _utc_date(moment: datetime) -> date:
    return moment.astimezone(UTC).date()


def _fetch_batch(
    locations: Sequence[Coordinate],
    start_date: date,
    end_date: date,
) -> list[tuple[Coordinate, HourlyForecast]]:
    params = [
        ("latitude", ",".join(str(location.lat) for location in locations)),
        ("longitude", ",".join(str(location.lon) for location in locations)),
        ("hourly", ",".join(HOURLY_VARIABLES)),
        ("wind_speed_unit", "mph"),
        ("precipitation_unit", "inch"),
        ("timezone", "GMT"),
        ("timeformat", "unixtime"),
        ("start_date", start_date.isoformat()),
        ("end_date", end_date.isoformat()),
    ]
    body = get_json(PROVIDER, OPEN_METEO_URL, params)
    entries = body if isinstance(body, list) else [body]
    if len(entries) != len(locations):
        raise ProviderError(
            f"{PROVIDER} returned {len(entries)} forecasts for {len(locations)} locations."
        )
    return [
        (location, _parse_forecast(entry))
        for location, entry in zip(locations, entries, strict=True)
    ]


def _parse_forecast(entry: dict[str, Any]) -> HourlyForecast:
    hourly = entry["hourly"]
    return HourlyForecast(
        start_timestamp=hourly["time"][0],
        wind_mph=_values(hourly["wind_speed_10m"]),
        rain_in_per_hr=_values(hourly["rain"]),
        snow_in_per_hr=_values(hourly["snowfall"]),
    )


def _values(series: Sequence[float | None]) -> tuple[float, ...]:
    return tuple(value or 0.0 for value in series)
