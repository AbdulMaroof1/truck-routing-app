from collections.abc import Mapping

from routing.domain import (
    CheckpointPosition,
    CheckpointRisk,
    Coordinate,
    HourlyForecast,
    PlannedCheckpoint,
    PlannedRoute,
    Route,
    TripPlan,
    TripRequest,
)
from routing.geo import snap_to_grid
from routing.services.checkpoints import build_checkpoints
from routing.services.recommend import recommend_route, summarize_route
from routing.services.risk import assess_checkpoint
from routing.services.routing import get_route_options
from routing.services.weather import get_forecasts

WEATHER_CELL_DEGREES = 0.1

Forecasts = Mapping[Coordinate, HourlyForecast]


def plan_trip(request: TripRequest) -> TripPlan:
    routes = get_route_options(request.origin.coordinate, request.destination.coordinate)
    positions = {
        route.id: build_checkpoints(route, request.interval_miles, request.departure)
        for route in routes
    }

    all_positions = [
        position for route_positions in positions.values() for position in route_positions
    ]
    forecasts = get_forecasts(
        (snap_to_grid(position.coordinate, WEATHER_CELL_DEGREES) for position in all_positions),
        start=request.departure,
        end=max(position.eta for position in all_positions),
    )

    planned_routes = tuple(
        _plan_route(route, positions[route.id], forecasts, request.load_lb) for route in routes
    )
    recommendation = recommend_route([planned.summary for planned in planned_routes])
    return TripPlan(routes=planned_routes, recommendation=recommendation)


def _plan_route(
    route: Route,
    positions: list[CheckpointPosition],
    forecasts: Forecasts,
    load_lb: float,
) -> PlannedRoute:
    checkpoints = tuple(_plan_checkpoint(position, forecasts, load_lb) for position in positions)
    summary = summarize_route(
        route.id,
        [
            CheckpointRisk(mile=checkpoint.position.mile, level=checkpoint.risk.level)
            for checkpoint in checkpoints
        ],
        route.duration_seconds,
    )
    return PlannedRoute(route=route, checkpoints=checkpoints, summary=summary)


def _plan_checkpoint(
    position: CheckpointPosition,
    forecasts: Forecasts,
    load_lb: float,
) -> PlannedCheckpoint:
    forecast = forecasts[snap_to_grid(position.coordinate, WEATHER_CELL_DEGREES)]
    weather = forecast.at(position.eta)
    return PlannedCheckpoint(
        position=position, weather=weather, risk=assess_checkpoint(weather, load_lb)
    )
