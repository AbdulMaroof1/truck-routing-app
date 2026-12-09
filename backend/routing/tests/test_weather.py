from collections.abc import Callable
from datetime import UTC, datetime

import httpx
import pytest

from routing.domain import Coordinate, HourlyForecast
from routing.services.http import ProviderError
from routing.services.weather import LOCATIONS_PER_REQUEST, get_forecasts
from routing.tests.factories import open_meteo_handler

Installer = Callable[[Callable[[httpx.Request], httpx.Response]], None]

START = datetime(2026, 12, 10, 6, 0, tzinfo=UTC)
END = datetime(2026, 12, 11, 6, 0, tzinfo=UTC)
DALLAS = Coordinate(lat=32.8, lon=-96.8)
TULSA = Coordinate(lat=36.2, lon=-96.0)


def windy_by_hour(lat: float, lon: float, hour: int) -> tuple[float, float, float]:
    return float(hour), 0.01 * hour, 0.0


def test_get_forecasts_returns_one_forecast_per_location(mock_provider: Installer) -> None:
    mock_provider(open_meteo_handler(windy_by_hour))

    forecasts = get_forecasts([DALLAS, TULSA, DALLAS], START, END)

    assert set(forecasts) == {DALLAS, TULSA}
    sample = forecasts[DALLAS].at(datetime(2026, 12, 10, 9, 0, tzinfo=UTC))
    assert sample.wind_mph == 9
    assert sample.rain_in_per_hr == pytest.approx(0.09)


def test_get_forecasts_requests_imperial_units(mock_provider: Installer) -> None:
    calls: list[httpx.Request] = []
    mock_provider(open_meteo_handler(calls=calls))

    get_forecasts([DALLAS], START, END)

    params = calls[0].url.params
    assert params["wind_speed_unit"] == "mph"
    assert params["precipitation_unit"] == "inch"
    assert params["start_date"] == "2026-12-10"
    assert params["end_date"] == "2026-12-11"


def test_get_forecasts_uses_cache(mock_provider: Installer) -> None:
    calls: list[httpx.Request] = []
    mock_provider(open_meteo_handler(calls=calls))

    get_forecasts([DALLAS], START, END)
    get_forecasts([DALLAS, TULSA], START, END)

    assert len(calls) == 2
    assert calls[1].url.params["latitude"] == str(TULSA.lat)


def test_get_forecasts_splits_large_requests(mock_provider: Installer) -> None:
    calls: list[httpx.Request] = []
    mock_provider(open_meteo_handler(calls=calls))
    locations = [Coordinate(lat=30 + index * 0.01, lon=-97.0) for index in range(250)]

    forecasts = get_forecasts(locations, START, END)

    assert len(forecasts) == 250
    assert len(calls) == -(-250 // LOCATIONS_PER_REQUEST)


def test_get_forecasts_rejects_mismatched_response(mock_provider: Installer) -> None:
    mock_provider(lambda request: httpx.Response(200, json=[]))

    with pytest.raises(ProviderError, match="0 forecasts for 2 locations"):
        get_forecasts([DALLAS, TULSA], START, END)


def test_hourly_forecast_picks_nearest_hour_and_clamps() -> None:
    start = int(START.timestamp())
    forecast = HourlyForecast(
        start_timestamp=start,
        wind_mph=(10, 20, 30),
        rain_in_per_hr=(0, 0, 0),
        snow_in_per_hr=(0, 0, 0),
    )

    assert forecast.at(datetime(2026, 12, 10, 7, 20, tzinfo=UTC)).wind_mph == 20
    assert forecast.at(datetime(2026, 12, 10, 7, 40, tzinfo=UTC)).wind_mph == 30
    assert forecast.at(datetime(2026, 12, 9, 0, 0, tzinfo=UTC)).wind_mph == 10
    assert forecast.at(datetime(2026, 12, 20, 0, 0, tzinfo=UTC)).wind_mph == 30
