from collections.abc import Callable, Iterator

import httpx
import pytest
from django.core.cache import cache

from routing.services import http

Handler = Callable[[httpx.Request], httpx.Response]


def _reject_network(request: httpx.Request) -> httpx.Response:
    raise AssertionError(f"Unexpected network call to {request.url.host}")


@pytest.fixture(autouse=True)
def isolated_providers(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    cache.clear()
    monkeypatch.setattr(
        http, "client", httpx.Client(transport=httpx.MockTransport(_reject_network))
    )
    yield
    cache.clear()


@pytest.fixture
def mock_provider(monkeypatch: pytest.MonkeyPatch) -> Callable[[Handler], None]:
    def install(handler: Handler) -> None:
        monkeypatch.setattr(http, "client", httpx.Client(transport=httpx.MockTransport(handler)))

    return install
