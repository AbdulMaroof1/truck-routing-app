import hashlib
from collections.abc import Callable

from django.core.cache import cache


def make_cache_key(prefix: str, *parts: object) -> str:
    digest = hashlib.sha256("|".join(map(str, parts)).encode()).hexdigest()
    return f"{prefix}:{digest}"


def get_or_compute[T](key: str, timeout_seconds: int, compute: Callable[[], T]) -> T:
    cached = cache.get(key)
    if cached is not None:
        return cached
    value = compute()
    cache.set(key, value, timeout_seconds)
    return value
