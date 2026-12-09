import logging
from collections.abc import Iterable
from typing import Any

from routing.domain import Coordinate, Place
from routing.services.caching import get_or_compute, make_cache_key
from routing.services.http import ProviderError, get_json

logger = logging.getLogger(__name__)

PHOTON_PROVIDER = "Photon"
PHOTON_URL = "https://photon.komoot.io/api/"
PHOTON_TIMEOUT_SECONDS = 4

FALLBACK_PROVIDER = "Open-Meteo geocoding"
FALLBACK_URL = "https://geocoding-api.open-meteo.com/v1/search"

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
    try:
        return _fetch_photon(query, limit)
    except ProviderError as error:
        logger.warning("%s; using %s", error, FALLBACK_PROVIDER)
        return _fetch_fallback(query, limit)


def _fetch_photon(query: str, limit: int) -> list[Place]:
    body = get_json(
        PHOTON_PROVIDER,
        PHOTON_URL,
        [("q", query), ("limit", str(limit)), ("lang", "en")],
        timeout=PHOTON_TIMEOUT_SECONDS,
    )
    return [_parse_photon_feature(feature) for feature in body.get("features", [])]


def _fetch_fallback(query: str, limit: int) -> list[Place]:
    body = get_json(
        FALLBACK_PROVIDER,
        FALLBACK_URL,
        [("name", query), ("count", str(limit)), ("language", "en"), ("format", "json")],
    )
    return [_parse_fallback_result(result) for result in body.get("results", [])]


def _parse_photon_feature(feature: dict[str, Any]) -> Place:
    lon, lat = feature["geometry"]["coordinates"][:2]
    properties = feature["properties"]
    street_address = " ".join(
        part for part in (properties.get("housenumber"), properties.get("street")) if part
    )
    label = _join_unique(
        (
            properties.get("name") or street_address,
            properties.get("city"),
            properties.get("state"),
            properties.get("country"),
        )
    )
    return Place(label=label, coordinate=Coordinate(lat=lat, lon=lon))


def _parse_fallback_result(result: dict[str, Any]) -> Place:
    label = _join_unique((result.get("name"), result.get("admin1"), result.get("country")))
    coordinate = Coordinate(lat=result["latitude"], lon=result["longitude"])
    return Place(label=label, coordinate=coordinate)


def _join_unique(candidates: Iterable[str | None]) -> str:
    parts: list[str] = []
    for candidate in candidates:
        if candidate and candidate not in parts:
            parts.append(candidate)
    return ", ".join(parts)
