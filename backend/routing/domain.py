from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime
from enum import IntEnum, StrEnum


class RiskLevel(IntEnum):
    LOW = 0
    MODERATE = 1
    HIGH = 2
    SEVERE = 3
    NO_TRAVEL = 4


@dataclass(frozen=True, slots=True)
class Coordinate:
    lat: float
    lon: float


@dataclass(frozen=True, slots=True)
class Place:
    label: str
    coordinate: Coordinate


@dataclass(frozen=True, slots=True)
class Route:
    id: str
    distance_miles: float
    duration_seconds: float
    coordinates: tuple[Coordinate, ...]
    cumulative_miles: tuple[float, ...]
    cumulative_seconds: tuple[float, ...]


@dataclass(frozen=True, slots=True)
class WeatherSample:
    wind_mph: float
    rain_in_per_hr: float
    snow_in_per_hr: float


@dataclass(frozen=True, slots=True)
class RiskAssessment:
    level: RiskLevel
    wind_level: RiskLevel
    rain_level: RiskLevel
    snow_level: RiskLevel
    load_adjusted: bool


@dataclass(frozen=True, slots=True)
class CheckpointRisk:
    mile: float
    level: RiskLevel


@dataclass(frozen=True, slots=True)
class RouteSummary:
    route_id: str
    distance_miles: float
    duration_seconds: float
    miles_by_level: Mapping[RiskLevel, float]
    average_risk: float

    def miles_at(self, level: RiskLevel) -> float:
        return self.miles_by_level.get(level, 0.0)

    @property
    def travelable(self) -> bool:
        return self.miles_at(RiskLevel.NO_TRAVEL) == 0


class RecommendationReason(StrEnum):
    ONLY_ROUTE = "only_route"
    FEWEST_NO_TRAVEL_MILES = "fewest_no_travel_miles"
    FEWEST_SEVERE_MILES = "fewest_severe_miles"
    FEWEST_HIGH_MILES = "fewest_high_miles"
    LOWEST_AVERAGE_RISK = "lowest_average_risk"
    SHORTEST_DURATION = "shortest_duration"
    TIED = "tied"


@dataclass(frozen=True, slots=True)
class Recommendation:
    route_id: str
    reason: RecommendationReason
    ranked_route_ids: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class CheckpointPosition:
    mile: float
    coordinate: Coordinate
    eta: datetime


@dataclass(frozen=True, slots=True)
class HourlyForecast:
    start_timestamp: int
    wind_mph: tuple[float, ...]
    rain_in_per_hr: tuple[float, ...]
    snow_in_per_hr: tuple[float, ...]

    def at(self, moment: datetime) -> WeatherSample:
        hours_from_start = round((moment.timestamp() - self.start_timestamp) / 3600)
        index = min(max(hours_from_start, 0), len(self.wind_mph) - 1)
        return WeatherSample(
            wind_mph=self.wind_mph[index],
            rain_in_per_hr=self.rain_in_per_hr[index],
            snow_in_per_hr=self.snow_in_per_hr[index],
        )


@dataclass(frozen=True, slots=True)
class TripRequest:
    origin: Place
    destination: Place
    departure: datetime
    load_lb: float
    interval_miles: int


@dataclass(frozen=True, slots=True)
class PlannedCheckpoint:
    position: CheckpointPosition
    weather: WeatherSample
    risk: RiskAssessment


@dataclass(frozen=True, slots=True)
class PlannedRoute:
    route: Route
    checkpoints: tuple[PlannedCheckpoint, ...]
    summary: RouteSummary


@dataclass(frozen=True, slots=True)
class TripPlan:
    routes: tuple[PlannedRoute, ...]
    recommendation: Recommendation


@dataclass(frozen=True, slots=True)
class Heatmap:
    start: datetime
    points: tuple[Coordinate, ...]
    frames: tuple[tuple[float, ...], ...]
