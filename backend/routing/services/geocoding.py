from typing import Any

from routing.domain import Coordinate, Place
from routing.services.caching import get_or_compute, make_cache_key
from routing.services.http import get_json

PROVIDER = "Photon"
PHOTON_URL = "https://photon.komoot.io/api/"
SUGGESTION_LIMIT = 5
GEOCODE_CACHE_SECONDS = 24 * 60 * 60


class PlaceNotFoundError(LookupError):
    pass


def search_places(query: str, limit: int = SUGGESTION_LIMIT) -> list[Place]:
    normalized = " ".join(query.split())
    key = make_cache_key("places", normalized.lower(), limit)
    return get_or_compute(key, GEOCODE_CACHE_SECONDS, lambda: _fetch_places(normalized, limit))


def geocode(query: str) -> Place:
    places = search_places(query, limit=1)
    if not places:
        raise PlaceNotFoundError(f"No location found for '{query}'.")
    return places[0]


def _fetch_places(query: str, limit: int) -> list[Place]:
    body = get_json(PROVIDER, PHOTON_URL, [("q", query), ("limit", str(limit)), ("lang", "en")])
    return [_parse_feature(feature) for feature in body.get("features", [])]


def _parse_feature(feature: dict[str, Any]) -> Place:
    lon, lat = feature["geometry"]["coordinates"][:2]
    return Place(label=_label(feature["properties"]), coordinate=Coordinate(lat=lat, lon=lon))


def _label(properties: dict[str, Any]) -> str:
    street_address = " ".join(
        part for part in (properties.get("housenumber"), properties.get("street")) if part
    )
    candidates = (
        properties.get("name") or street_address,
        properties.get("city"),
        properties.get("state"),
        properties.get("country"),
    )

    parts: list[str] = []
    for candidate in candidates:
        if candidate and candidate not in parts:
            parts.append(candidate)
    return ", ".join(parts)
