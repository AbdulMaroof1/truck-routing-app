from typing import Any

from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import exception_handler

from routing.services.geocoding import PlaceNotFoundError
from routing.services.http import ProviderError, ProviderRateLimitError


def api_exception_handler(exc: Exception, context: dict[str, Any]) -> Response | None:
    if isinstance(exc, ProviderRateLimitError):
        return Response({"detail": str(exc)}, status=status.HTTP_503_SERVICE_UNAVAILABLE)
    if isinstance(exc, ProviderError):
        return Response({"detail": str(exc)}, status=status.HTTP_502_BAD_GATEWAY)
    if isinstance(exc, PlaceNotFoundError):
        return Response({"detail": str(exc)}, status=status.HTTP_404_NOT_FOUND)
    return exception_handler(exc, context)
