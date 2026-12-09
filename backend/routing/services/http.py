from collections.abc import Sequence
from typing import Any

import httpx

USER_AGENT = "truck-routing-app/1.0"
REQUEST_TIMEOUT_SECONDS = 15

QueryParams = Sequence[tuple[str, str]]


class ProviderError(Exception):
    pass


class ProviderRateLimitError(ProviderError):
    pass


client = httpx.Client(
    timeout=REQUEST_TIMEOUT_SECONDS,
    headers={"User-Agent": USER_AGENT},
)


def get_json(
    provider: str,
    url: str,
    params: QueryParams,
    timeout: float = REQUEST_TIMEOUT_SECONDS,
) -> Any:
    # httpx error messages include the request URL, which carries API keys.
    try:
        response = client.get(url, params=list(params), timeout=timeout)
    except httpx.TimeoutException:
        raise ProviderError(f"{provider} timed out.") from None
    except httpx.HTTPError:
        raise ProviderError(f"{provider} request failed.") from None

    if response.status_code == httpx.codes.TOO_MANY_REQUESTS:
        raise ProviderRateLimitError(f"{provider} rate limit reached. Try again in a minute.")
    if response.is_error:
        raise ProviderError(f"{provider} returned status {response.status_code}.")

    try:
        return response.json()
    except ValueError:
        raise ProviderError(f"{provider} returned an invalid response.") from None
