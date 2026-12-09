from collections.abc import Callable
from typing import Any

import httpx
import pytest
from django.urls import reverse
from rest_framework.test import APIClient

from routing.domain import Coordinate
from routing.services.geocoding import PlaceNotFoundError, geocode, search_places
from routing.services.http import ProviderError

Installer = Callable[[Callable[[httpx.Request], httpx.Response]], None]


def photon_feature(lon: float, lat: float, **properties: Any) -> dict[str, Any]:
    return {"geometry": {"coordinates": [lon, lat]}, "properties": properties}


DALLAS_FEATURE = photon_feature(
    -96.79, 32.77, name="Dallas", state="Texas", country="United States"
)
ADDRESS_FEATURE = photon_feature(
    -97.33,
    32.75,
    housenumber="100",
    street="Main Street",
    city="Fort Worth",
    state="Texas",
    country="United States",
)


def photon_response(*features: dict[str, Any]) -> Callable[[httpx.Request], httpx.Response]:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"features": list(features)})

    return handler


def test_search_places_builds_labels(mock_provider: Installer) -> None:
    mock_provider(photon_response(DALLAS_FEATURE, ADDRESS_FEATURE))

    places = search_places("dallas")

    assert [place.label for place in places] == [
        "Dallas, Texas, United States",
        "100 Main Street, Fort Worth, Texas, United States",
    ]
    assert places[0].coordinate == Coordinate(lat=32.77, lon=-96.79)


def test_search_places_is_cached(mock_provider: Installer) -> None:
    calls: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        return httpx.Response(200, json={"features": [DALLAS_FEATURE]})

    mock_provider(handler)

    search_places("Dallas")
    search_places("  dallas ")

    assert len(calls) == 1


def test_geocode_returns_first_match(mock_provider: Installer) -> None:
    mock_provider(photon_response(DALLAS_FEATURE))

    assert geocode("Dallas").label == "Dallas, Texas, United States"


def test_geocode_raises_when_nothing_found(mock_provider: Installer) -> None:
    mock_provider(photon_response())

    with pytest.raises(PlaceNotFoundError):
        geocode("nowhere")


FALLBACK_DALLAS = {
    "name": "Dallas",
    "latitude": 32.78,
    "longitude": -96.81,
    "admin1": "Texas",
    "country": "United States",
}


def by_host(
    photon: Callable[[httpx.Request], httpx.Response],
    fallback: Callable[[httpx.Request], httpx.Response],
) -> Callable[[httpx.Request], httpx.Response]:
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.host == "photon.komoot.io":
            return photon(request)
        return fallback(request)

    return handler


def fallback_response(*results: dict[str, Any]) -> Callable[[httpx.Request], httpx.Response]:
    def handler(request: httpx.Request) -> httpx.Response:
        body: dict[str, Any] = {"results": list(results)} if results else {}
        return httpx.Response(200, json=body)

    return handler


def photon_timeout(request: httpx.Request) -> httpx.Response:
    raise httpx.ReadTimeout("timed out", request=request)


def test_search_places_falls_back_when_photon_times_out(mock_provider: Installer) -> None:
    mock_provider(by_host(photon_timeout, fallback_response(FALLBACK_DALLAS)))

    places = search_places("Dallas")

    assert [place.label for place in places] == ["Dallas, Texas, United States"]
    assert places[0].coordinate == Coordinate(lat=32.78, lon=-96.81)


def test_search_places_falls_back_when_photon_errors(mock_provider: Installer) -> None:
    mock_provider(by_host(lambda request: httpx.Response(502), fallback_response(FALLBACK_DALLAS)))

    assert geocode("Dallas").label == "Dallas, Texas, United States"


def test_fallback_without_results_finds_nothing(mock_provider: Installer) -> None:
    mock_provider(by_host(photon_timeout, fallback_response()))

    with pytest.raises(PlaceNotFoundError):
        geocode("nowhere")


def test_fallback_is_not_called_when_photon_succeeds(mock_provider: Installer) -> None:
    hosts: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        hosts.append(request.url.host)
        return httpx.Response(200, json={"features": [DALLAS_FEATURE]})

    mock_provider(handler)

    search_places("Dallas")

    assert hosts == ["photon.komoot.io"]


def test_search_places_raises_when_both_providers_fail(mock_provider: Installer) -> None:
    mock_provider(lambda request: httpx.Response(503))

    with pytest.raises(ProviderError, match="Open-Meteo geocoding returned status 503"):
        search_places("Dallas")


def test_places_endpoint_returns_suggestions(mock_provider: Installer) -> None:
    mock_provider(photon_response(DALLAS_FEATURE))

    response = APIClient().get(reverse("places"), {"q": "Dallas"})

    assert response.status_code == 200
    assert response.json() == [
        {"label": "Dallas, Texas, United States", "lat": 32.77, "lon": -96.79}
    ]


def test_places_endpoint_rejects_short_query() -> None:
    response = APIClient().get(reverse("places"), {"q": "d"})

    assert response.status_code == 400


def test_places_endpoint_maps_provider_failure_to_502(mock_provider: Installer) -> None:
    mock_provider(lambda request: httpx.Response(500))

    response = APIClient().get(reverse("places"), {"q": "Dallas"})

    assert response.status_code == 502


def test_places_endpoint_maps_rate_limit_to_503(mock_provider: Installer) -> None:
    mock_provider(lambda request: httpx.Response(429))

    response = APIClient().get(reverse("places"), {"q": "Dallas"})

    assert response.status_code == 503
    assert "rate limit" in response.json()["detail"]
