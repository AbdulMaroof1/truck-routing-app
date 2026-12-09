from bisect import bisect_left, bisect_right
from datetime import datetime, timedelta

from routing.domain import CheckpointPosition, Coordinate, Route

CHECKPOINT_INTERVALS_MILES = (10, 25, 50)
MIN_FINAL_SEGMENT_MILES = 0.05


def build_checkpoints(
    route: Route,
    interval_miles: float,
    departure: datetime,
) -> list[CheckpointPosition]:
    if interval_miles <= 0:
        raise ValueError("Checkpoint interval must be positive.")

    return [
        CheckpointPosition(
            mile=mile,
            coordinate=point_at_mile(route, mile),
            eta=departure + timedelta(seconds=seconds_at_mile(route, mile)),
        )
        for mile in checkpoint_miles(route_length_miles(route), interval_miles)
    ]


def route_length_miles(route: Route) -> float:
    return route.cumulative_miles[-1]


def checkpoint_miles(total_miles: float, interval_miles: float) -> list[float]:
    marks = [index * interval_miles for index in range(int(total_miles // interval_miles) + 1)]
    if total_miles - marks[-1] > MIN_FINAL_SEGMENT_MILES:
        marks.append(total_miles)
    return marks


def _locate(route: Route, mile: float) -> tuple[int, float]:
    """Index of the coordinate ending the stretch containing `mile`, and the fraction along it."""
    cumulative = route.cumulative_miles
    index = bisect_left(cumulative, mile)
    if index == 0:
        return 0, 0.0
    if index >= len(cumulative):
        return len(cumulative) - 1, 1.0
    span = cumulative[index] - cumulative[index - 1]
    fraction = (mile - cumulative[index - 1]) / span if span > 0 else 1.0
    return index, fraction


def point_at_mile(route: Route, mile: float) -> Coordinate:
    index, fraction = _locate(route, mile)
    if index == 0:
        return route.coordinates[0]
    start, end = route.coordinates[index - 1], route.coordinates[index]
    return Coordinate(
        lat=start.lat + (end.lat - start.lat) * fraction,
        lon=start.lon + (end.lon - start.lon) * fraction,
    )


def seconds_at_mile(route: Route, mile: float) -> float:
    index, fraction = _locate(route, mile)
    if index == 0:
        return route.cumulative_seconds[0]
    start, end = route.cumulative_seconds[index - 1], route.cumulative_seconds[index]
    return start + (end - start) * fraction


def slice_route(route: Route, start_mile: float, end_mile: float) -> list[Coordinate]:
    first_inside = bisect_right(route.cumulative_miles, start_mile)
    first_after = bisect_left(route.cumulative_miles, end_mile)
    return [
        point_at_mile(route, start_mile),
        *route.coordinates[first_inside:first_after],
        point_at_mile(route, end_mile),
    ]
