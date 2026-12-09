import pytest

from routing.domain import RiskLevel, WeatherSample
from routing.services.risk import (
    assess_checkpoint,
    classify_rain,
    classify_snow,
    classify_wind,
    continuous_risk,
    load_rule_minimum,
)

LIGHT_LOAD_LB = 20_000


@pytest.mark.parametrize(
    ("wind_mph", "expected"),
    [
        (0, RiskLevel.LOW),
        (24.9, RiskLevel.LOW),
        (25, RiskLevel.MODERATE),
        (34.9, RiskLevel.MODERATE),
        (35, RiskLevel.HIGH),
        (44.9, RiskLevel.HIGH),
        (45, RiskLevel.SEVERE),
        (54.9, RiskLevel.SEVERE),
        (55, RiskLevel.NO_TRAVEL),
        (80, RiskLevel.NO_TRAVEL),
    ],
)
def test_classify_wind(wind_mph: float, expected: RiskLevel) -> None:
    assert classify_wind(wind_mph) == expected


@pytest.mark.parametrize(
    ("rain_in_per_hr", "expected"),
    [
        (0, RiskLevel.LOW),
        (0.09, RiskLevel.LOW),
        (0.10, RiskLevel.MODERATE),
        (0.24, RiskLevel.MODERATE),
        (0.25, RiskLevel.HIGH),
        (0.49, RiskLevel.HIGH),
        (0.50, RiskLevel.SEVERE),
        (1.00, RiskLevel.SEVERE),
        (1.01, RiskLevel.NO_TRAVEL),
    ],
)
def test_classify_rain(rain_in_per_hr: float, expected: RiskLevel) -> None:
    assert classify_rain(rain_in_per_hr) == expected


@pytest.mark.parametrize(
    ("snow_in_per_hr", "expected"),
    [
        (0, RiskLevel.LOW),
        (0.49, RiskLevel.LOW),
        (0.5, RiskLevel.MODERATE),
        (0.99, RiskLevel.MODERATE),
        (1.0, RiskLevel.HIGH),
        (1.99, RiskLevel.HIGH),
        (2.0, RiskLevel.SEVERE),
        (3.0, RiskLevel.SEVERE),
        (3.01, RiskLevel.NO_TRAVEL),
    ],
)
def test_classify_snow(snow_in_per_hr: float, expected: RiskLevel) -> None:
    assert classify_snow(snow_in_per_hr) == expected


@pytest.mark.parametrize(
    ("wind_mph", "load_lb", "expected"),
    [
        (55, 0, RiskLevel.NO_TRAVEL),
        (45, 30_001, RiskLevel.NO_TRAVEL),
        (54.9, 45_000, RiskLevel.NO_TRAVEL),
        (45, 30_000, RiskLevel.LOW),
        (35, 40_001, RiskLevel.SEVERE),
        (44.9, 40_001, RiskLevel.SEVERE),
        (35, 40_000, RiskLevel.LOW),
        (34.9, 80_000, RiskLevel.LOW),
    ],
)
def test_load_rule_minimum(wind_mph: float, load_lb: float, expected: RiskLevel) -> None:
    assert load_rule_minimum(wind_mph, load_lb) == expected


def test_assess_checkpoint_takes_worst_condition() -> None:
    weather = WeatherSample(wind_mph=10, rain_in_per_hr=0.30, snow_in_per_hr=0.6)

    assessment = assess_checkpoint(weather, LIGHT_LOAD_LB)

    assert assessment.level == RiskLevel.HIGH
    assert assessment.wind_level == RiskLevel.LOW
    assert assessment.rain_level == RiskLevel.HIGH
    assert assessment.snow_level == RiskLevel.MODERATE
    assert assessment.load_adjusted is False


def test_assess_checkpoint_heavy_load_raises_high_wind_to_severe() -> None:
    weather = WeatherSample(wind_mph=38, rain_in_per_hr=0, snow_in_per_hr=0)

    assessment = assess_checkpoint(weather, 42_000)

    assert assessment.level == RiskLevel.SEVERE
    assert assessment.wind_level == RiskLevel.HIGH
    assert assessment.load_adjusted is True


def test_assess_checkpoint_heavy_load_raises_severe_wind_to_no_travel() -> None:
    weather = WeatherSample(wind_mph=48, rain_in_per_hr=0, snow_in_per_hr=0)

    assessment = assess_checkpoint(weather, 35_000)

    assert assessment.level == RiskLevel.NO_TRAVEL
    assert assessment.load_adjusted is True


def test_assess_checkpoint_load_rule_never_lowers_risk() -> None:
    weather = WeatherSample(wind_mph=40, rain_in_per_hr=0, snow_in_per_hr=2.5)

    assessment = assess_checkpoint(weather, 42_000)

    assert assessment.level == RiskLevel.SEVERE
    assert assessment.load_adjusted is False


def test_assess_checkpoint_light_load_keeps_weather_level() -> None:
    weather = WeatherSample(wind_mph=48, rain_in_per_hr=0, snow_in_per_hr=0)

    assessment = assess_checkpoint(weather, LIGHT_LOAD_LB)

    assert assessment.level == RiskLevel.SEVERE
    assert assessment.load_adjusted is False


@pytest.mark.parametrize(
    ("weather", "load_lb", "expected"),
    [
        (WeatherSample(wind_mph=0, rain_in_per_hr=0, snow_in_per_hr=0), LIGHT_LOAD_LB, 0.0),
        (WeatherSample(wind_mph=30, rain_in_per_hr=0, snow_in_per_hr=0), LIGHT_LOAD_LB, 1.5),
        (WeatherSample(wind_mph=0, rain_in_per_hr=0.375, snow_in_per_hr=0), LIGHT_LOAD_LB, 2.5),
        (WeatherSample(wind_mph=0, rain_in_per_hr=0, snow_in_per_hr=5), LIGHT_LOAD_LB, 4.0),
        (WeatherSample(wind_mph=36, rain_in_per_hr=0, snow_in_per_hr=0), 42_000, 3.0),
        (WeatherSample(wind_mph=46, rain_in_per_hr=0, snow_in_per_hr=0), 35_000, 4.0),
    ],
)
def test_continuous_risk(weather: WeatherSample, load_lb: float, expected: float) -> None:
    assert continuous_risk(weather, load_lb) == pytest.approx(expected)


@pytest.mark.parametrize("wind_mph", [0, 24.9, 25, 34.9, 35, 44.9, 45, 54.9])
def test_continuous_risk_matches_discrete_level(wind_mph: float) -> None:
    weather = WeatherSample(wind_mph=wind_mph, rain_in_per_hr=0, snow_in_per_hr=0)

    assert int(continuous_risk(weather, LIGHT_LOAD_LB)) == classify_wind(wind_mph)
