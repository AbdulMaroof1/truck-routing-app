import math
from collections.abc import Sequence

from routing.domain import Coordinate

EARTH_RADIUS_MILES = 3958.8


def haversine_miles(start: Coordinate, end: Coordinate) -> float:
    lat1, lat2 = math.radians(start.lat), math.radians(end.lat)
    delta_lat = lat2 - lat1
    delta_lon = math.radians(end.lon - start.lon)
    a = (
        math.sin(delta_lat / 2) ** 2
        + math.cos(lat1) * math.cos(lat2) * math.sin(delta_lon / 2) ** 2
    )
    return 2 * EARTH_RADIUS_MILES * math.asin(math.sqrt(a))


def initial_bearing_degrees(start: Coordinate, end: Coordinate) -> float:
    lat1, lat2 = math.radians(start.lat), math.radians(end.lat)
    delta_lon = math.radians(end.lon - start.lon)
    x = math.sin(delta_lon) * math.cos(lat2)
    y = math.cos(lat1) * math.sin(lat2) - math.sin(lat1) * math.cos(lat2) * math.cos(delta_lon)
    return (math.degrees(math.atan2(x, y)) + 360) % 360


def destination_point(
    start: Coordinate, bearing_degrees: float, distance_miles: float
) -> Coordinate:
    angular_distance = distance_miles / EARTH_RADIUS_MILES
    bearing = math.radians(bearing_degrees)
    lat1, lon1 = math.radians(start.lat), math.radians(start.lon)

    lat2 = math.asin(
        math.sin(lat1) * math.cos(angular_distance)
        + math.cos(lat1) * math.sin(angular_distance) * math.cos(bearing)
    )
    lon2 = lon1 + math.atan2(
        math.sin(bearing) * math.sin(angular_distance) * math.cos(lat1),
        math.cos(angular_distance) - math.sin(lat1) * math.sin(lat2),
    )
    return Coordinate(lat=math.degrees(lat2), lon=(math.degrees(lon2) + 540) % 360 - 180)


def downsample(points: Sequence[Coordinate], max_points: int) -> list[Coordinate]:
    if len(points) <= max_points:
        return list(points)
    step = (len(points) - 1) / (max_points - 1)
    return [points[round(index * step)] for index in range(max_points)]


def _perpendicular_distance(point: Coordinate, start: Coordinate, end: Coordinate) -> float:
    dx, dy = end.lon - start.lon, end.lat - start.lat
    if dx == 0 and dy == 0:
        return math.hypot(point.lon - start.lon, point.lat - start.lat)
    t = ((point.lon - start.lon) * dx + (point.lat - start.lat) * dy) / (dx * dx + dy * dy)
    t = min(max(t, 0.0), 1.0)
    return math.hypot(point.lon - (start.lon + t * dx), point.lat - (start.lat + t * dy))


def simplify(points: Sequence[Coordinate], tolerance_degrees: float) -> list[Coordinate]:
    """Ramer-Douglas-Peucker line simplification, iterative to avoid recursion limits."""
    if len(points) < 3:
        return list(points)

    keep = [False] * len(points)
    keep[0] = keep[-1] = True
    stack = [(0, len(points) - 1)]

    while stack:
        first, last = stack.pop()
        farthest_index, farthest_distance = first, 0.0
        for index in range(first + 1, last):
            distance = _perpendicular_distance(points[index], points[first], points[last])
            if distance > farthest_distance:
                farthest_index, farthest_distance = index, distance
        if farthest_distance > tolerance_degrees:
            keep[farthest_index] = True
            stack.extend(((first, farthest_index), (farthest_index, last)))

    return [point for point, kept in zip(points, keep, strict=True) if kept]


def snap_to_grid(point: Coordinate, cell_degrees: float) -> Coordinate:
    return Coordinate(
        lat=round(round(point.lat / cell_degrees) * cell_degrees, 4),
        lon=round(round(point.lon / cell_degrees) * cell_degrees, 4),
    )
