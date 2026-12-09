from bisect import bisect_right
from itertools import pairwise

from routing.domain import RiskAssessment, RiskLevel, WeatherSample

Bounds = tuple[float, float, float, float]

WIND_BOUNDS_MPH: Bounds = (25, 35, 45, 55)
RAIN_BOUNDS_IN_PER_HR: Bounds = (0.10, 0.25, 0.50, 1.00)
SNOW_BOUNDS_IN_PER_HR: Bounds = (0.5, 1.0, 2.0, 3.0)

NO_TRAVEL_WIND_MPH = 55
HEAVY_LOAD_NO_TRAVEL_WIND_MPH = 45
HEAVY_LOAD_NO_TRAVEL_LB = 30_000
HEAVY_LOAD_SEVERE_WIND_MPH = 35
HEAVY_LOAD_SEVERE_LB = 40_000


def _classify(value: float, bounds: Bounds, *, strict_no_travel: bool) -> RiskLevel:
    *lower_bounds, no_travel_bound = bounds
    reaches_no_travel = value > no_travel_bound if strict_no_travel else value >= no_travel_bound
    if reaches_no_travel:
        return RiskLevel.NO_TRAVEL
    return RiskLevel(bisect_right(lower_bounds, value))


def classify_wind(wind_mph: float) -> RiskLevel:
    return _classify(wind_mph, WIND_BOUNDS_MPH, strict_no_travel=False)


def classify_rain(rain_in_per_hr: float) -> RiskLevel:
    return _classify(rain_in_per_hr, RAIN_BOUNDS_IN_PER_HR, strict_no_travel=True)


def classify_snow(snow_in_per_hr: float) -> RiskLevel:
    return _classify(snow_in_per_hr, SNOW_BOUNDS_IN_PER_HR, strict_no_travel=True)


def load_rule_minimum(wind_mph: float, load_lb: float) -> RiskLevel:
    if wind_mph >= NO_TRAVEL_WIND_MPH:
        return RiskLevel.NO_TRAVEL
    if wind_mph >= HEAVY_LOAD_NO_TRAVEL_WIND_MPH and load_lb > HEAVY_LOAD_NO_TRAVEL_LB:
        return RiskLevel.NO_TRAVEL
    if wind_mph >= HEAVY_LOAD_SEVERE_WIND_MPH and load_lb > HEAVY_LOAD_SEVERE_LB:
        return RiskLevel.SEVERE
    return RiskLevel.LOW


def assess_checkpoint(weather: WeatherSample, load_lb: float) -> RiskAssessment:
    wind_level = classify_wind(weather.wind_mph)
    rain_level = classify_rain(weather.rain_in_per_hr)
    snow_level = classify_snow(weather.snow_in_per_hr)

    weather_level = max(wind_level, rain_level, snow_level)
    level = max(weather_level, load_rule_minimum(weather.wind_mph, load_lb))

    return RiskAssessment(
        level=level,
        wind_level=wind_level,
        rain_level=rain_level,
        snow_level=snow_level,
        load_adjusted=level > weather_level,
    )


def _interpolate_level(value: float, bounds: Bounds) -> float:
    for level, (low, high) in enumerate(pairwise((0.0, *bounds))):
        if value < high:
            return level + (value - low) / (high - low)
    return float(RiskLevel.NO_TRAVEL)


def continuous_risk(weather: WeatherSample, load_lb: float) -> float:
    """Risk on a 0-4 scale that rises smoothly between thresholds, for heatmap intensity."""
    weather_risk = max(
        _interpolate_level(weather.wind_mph, WIND_BOUNDS_MPH),
        _interpolate_level(weather.rain_in_per_hr, RAIN_BOUNDS_IN_PER_HR),
        _interpolate_level(weather.snow_in_per_hr, SNOW_BOUNDS_IN_PER_HR),
    )
    return max(weather_risk, float(load_rule_minimum(weather.wind_mph, load_lb)))
