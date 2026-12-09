from collections.abc import Sequence
from datetime import datetime, timedelta

from routing.domain import Coordinate, Heatmap, Route
from routing.geo import destination_point, initial_bearing_degrees, snap_to_grid
from routing.services.checkpoints import checkpoint_miles, point_at_mile, route_length_miles
from routing.services.risk import continuous_risk
from routing.services.routing import get_route_options
from routing.services.weather import get_forecasts

FORECAST_HOURS = 48
HEATMAP_CELL_DEGREES = 0.25
CORRIDOR_OFFSETS_MILES = (-25.0, 0.0, 25.0)
SAMPLES_PER_ROUTE = 40
MIN_SAMPLE_SPACING_MILES = 10.0
BEARING_LOOKAHEAD_MILES = 1.0
INTENSITY_PRECISION = 2


def build_heatmap(
    origin: Coordinate,
    destination: Coordinate,
    departure: datetime,
    load_lb: float,
) -> Heatmap:
    routes = get_route_options(origin, destination)
    points = corridor_points(routes)
    start = departure.replace(minute=0, second=0, microsecond=0)
    forecasts = get_forecasts(points, start=start, end=start + timedelta(hours=FORECAST_HOURS))

    frames = tuple(
        tuple(
            round(continuous_risk(forecasts[point].at(moment), load_lb), INTENSITY_PRECISION)
            for point in points
        )
        for moment in (start + timedelta(hours=hour) for hour in range(FORECAST_HOURS + 1))
    )
    return Heatmap(start=start, points=points, frames=frames)


def corridor_points(routes: Sequence[Route]) -> tuple[Coordinate, ...]:
    cells: dict[Coordinate, None] = {}
    for route in routes:
        length = route_length_miles(route)
        spacing = max(MIN_SAMPLE_SPACING_MILES, length / SAMPLES_PER_ROUTE)
        for mile in checkpoint_miles(length, spacing):
            center = point_at_mile(route, mile)
            ahead = point_at_mile(route, min(mile + BEARING_LOOKAHEAD_MILES, length))
            behind = point_at_mile(route, max(mile - BEARING_LOOKAHEAD_MILES, 0.0))
            heading = initial_bearing_degrees(behind, ahead)
            for offset in CORRIDOR_OFFSETS_MILES:
                sample = destination_point(center, heading + 90, offset) if offset else center
                cells.setdefault(snap_to_grid(sample, HEATMAP_CELL_DEGREES))
    return tuple(cells)
