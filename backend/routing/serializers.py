from datetime import timedelta
from itertools import pairwise
from typing import Any

from django.utils import timezone
from rest_framework import serializers

from routing.domain import (
    Coordinate,
    Heatmap,
    Place,
    PlannedCheckpoint,
    PlannedRoute,
    RiskLevel,
    TripPlan,
    TripRequest,
)
from routing.geo import simplify
from routing.services.checkpoints import CHECKPOINT_INTERVALS_MILES, slice_route

MIN_QUERY_LENGTH = 2
MAX_QUERY_LENGTH = 200
MAX_LOAD_LB = 120_000
MAX_DEPARTURE_DAYS_AHEAD = 7
DEPARTURE_PAST_GRACE = timedelta(hours=1)
DEFAULT_INTERVAL_MILES = 25

COORDINATE_DECIMALS = 5
MILE_DECIMALS = 2
WEATHER_DECIMALS = 2
SEGMENT_SIMPLIFY_DEGREES = 0.0002


class PlaceQuerySerializer(serializers.Serializer):
    q = serializers.CharField(min_length=MIN_QUERY_LENGTH, max_length=MAX_QUERY_LENGTH)


class PlaceSerializer(serializers.Serializer):
    label = serializers.CharField()
    lat = serializers.FloatField(source="coordinate.lat")
    lon = serializers.FloatField(source="coordinate.lon")


class PlaceInputSerializer(serializers.Serializer):
    label = serializers.CharField(max_length=MAX_QUERY_LENGTH)
    lat = serializers.FloatField(min_value=-90, max_value=90)
    lon = serializers.FloatField(min_value=-180, max_value=180)

    def to_place(self, data: dict[str, Any]) -> Place:
        return Place(label=data["label"], coordinate=Coordinate(lat=data["lat"], lon=data["lon"]))


class TripRequestSerializer(serializers.Serializer):
    origin = PlaceInputSerializer()
    destination = PlaceInputSerializer()
    departure_time = serializers.DateTimeField()
    load_lb = serializers.FloatField(min_value=0, max_value=MAX_LOAD_LB)
    checkpoint_interval_miles = serializers.ChoiceField(
        choices=CHECKPOINT_INTERVALS_MILES,
        default=DEFAULT_INTERVAL_MILES,
    )

    def validate_departure_time(self, value: Any) -> Any:
        now = timezone.now()
        if value < now - DEPARTURE_PAST_GRACE:
            raise serializers.ValidationError("Departure time cannot be in the past.")
        if value > now + timedelta(days=MAX_DEPARTURE_DAYS_AHEAD):
            raise serializers.ValidationError(
                f"Departure must be within the next {MAX_DEPARTURE_DAYS_AHEAD} days."
            )
        return value

    def validate(self, attrs: dict[str, Any]) -> dict[str, Any]:
        origin, destination = attrs["origin"], attrs["destination"]
        if (origin["lat"], origin["lon"]) == (destination["lat"], destination["lon"]):
            raise serializers.ValidationError("Origin and destination must be different.")
        return attrs

    def to_trip_request(self) -> TripRequest:
        data = self.validated_data
        place_input = PlaceInputSerializer()
        return TripRequest(
            origin=place_input.to_place(data["origin"]),
            destination=place_input.to_place(data["destination"]),
            departure=data["departure_time"],
            load_lb=data["load_lb"],
            interval_miles=int(data["checkpoint_interval_miles"]),
        )


def _position(coordinate: Coordinate) -> list[float]:
    return [round(coordinate.lon, COORDINATE_DECIMALS), round(coordinate.lat, COORDINATE_DECIMALS)]


def _serialize_checkpoint(checkpoint: PlannedCheckpoint) -> dict[str, Any]:
    position, weather, risk = checkpoint.position, checkpoint.weather, checkpoint.risk
    return {
        "mile": round(position.mile, MILE_DECIMALS),
        "lat": round(position.coordinate.lat, COORDINATE_DECIMALS),
        "lon": round(position.coordinate.lon, COORDINATE_DECIMALS),
        "eta": position.eta.isoformat(),
        "weather": {
            "wind_mph": round(weather.wind_mph, WEATHER_DECIMALS),
            "rain_in_per_hr": round(weather.rain_in_per_hr, WEATHER_DECIMALS),
            "snow_in_per_hr": round(weather.snow_in_per_hr, WEATHER_DECIMALS),
        },
        "risk": {
            "level": risk.level.name,
            "wind_level": risk.wind_level.name,
            "rain_level": risk.rain_level.name,
            "snow_level": risk.snow_level.name,
            "load_adjusted": risk.load_adjusted,
        },
    }


def _serialize_segments(planned: PlannedRoute) -> list[dict[str, Any]]:
    segments = []
    for start, end in pairwise(planned.checkpoints):
        coordinates = slice_route(planned.route, start.position.mile, end.position.mile)
        segments.append(
            {
                "from_mile": round(start.position.mile, MILE_DECIMALS),
                "to_mile": round(end.position.mile, MILE_DECIMALS),
                "level": max(start.risk.level, end.risk.level).name,
                "coordinates": [
                    _position(point) for point in simplify(coordinates, SEGMENT_SIMPLIFY_DEGREES)
                ],
            }
        )
    return segments


def _serialize_route(planned: PlannedRoute) -> dict[str, Any]:
    summary = planned.summary
    return {
        "id": planned.route.id,
        "distance_miles": round(summary.distance_miles, MILE_DECIMALS),
        "duration_seconds": round(summary.duration_seconds),
        "summary": {
            "miles_by_level": {
                level.name: round(summary.miles_at(level), MILE_DECIMALS) for level in RiskLevel
            },
            "average_risk": round(summary.average_risk, 2),
            "travelable": summary.travelable,
        },
        "segments": _serialize_segments(planned),
        "checkpoints": [_serialize_checkpoint(checkpoint) for checkpoint in planned.checkpoints],
    }


def serialize_plan(plan: TripPlan) -> dict[str, Any]:
    recommendation = plan.recommendation
    return {
        "recommendation": {
            "route_id": recommendation.route_id,
            "reason": recommendation.reason.value,
            "ranked_route_ids": list(recommendation.ranked_route_ids),
        },
        "routes": [_serialize_route(planned) for planned in plan.routes],
    }


def serialize_heatmap(heatmap: Heatmap) -> dict[str, Any]:
    return {
        "start": heatmap.start.isoformat(),
        "points": [_position(point) for point in heatmap.points],
        "frames": [list(frame) for frame in heatmap.frames],
    }
