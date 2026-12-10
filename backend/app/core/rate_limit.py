from __future__ import annotations

import logging
import time

from fastapi import HTTPException, Request

from app.core.config import get_settings
from app.core.redis_client import get_async_redis_client

logger = logging.getLogger("poshan_setu.rate_limit")

# Process-local fixed-window fallback (non-production only): key -> (count, expires_at_monotonic)
_LOCAL_RATE_COUNTERS: dict[str, tuple[int, float]] = {}


def reset_local_rate_limits(prefix: str | None = None) -> None:
    """Synchronously clear in-process rate-limit fallback counters."""
    if prefix:
        for k in [key for key in _LOCAL_RATE_COUNTERS if key.startswith(prefix)]:
            _LOCAL_RATE_COUNTERS.pop(k, None)
    else:
        _LOCAL_RATE_COUNTERS.clear()


async def reset_rate_limits(prefix: str | None = None) -> None:
    """Clear rate-limit counters in local fallback and async Redis."""
    reset_local_rate_limits(prefix)
    try:
        client = get_async_redis_client()
        pattern = f"{prefix}*" if prefix else "rl:*"
        keys = [k async for k in client.scan_iter(pattern)]
        if keys:
            await client.delete(*keys)
    except Exception:
        pass


def get_client_ip(request: Request) -> str:
    forwarded = request.headers.get("x-forwarded-for", "").strip()
    if forwarded:
        first_hop = forwarded.split(",")[0].strip()
        if first_hop:
            return first_hop
    if request.client and request.client.host:
        return request.client.host
    return "unknown"


def _local_get_count(key: str) -> tuple[int, int]:
    now = time.monotonic()
    entry = _LOCAL_RATE_COUNTERS.get(key)
    if entry is None:
        return 0, 0
    count, expires_at = entry
    if expires_at <= now:
        _LOCAL_RATE_COUNTERS.pop(key, None)
        return 0, 0
    return count, max(1, int(expires_at - now))


def _local_incr(key: str, window_seconds: int) -> tuple[int, int]:
    now = time.monotonic()
    entry = _LOCAL_RATE_COUNTERS.get(key)
    if entry is None or entry[1] <= now:
        expires_at = now + window_seconds
        _LOCAL_RATE_COUNTERS[key] = (1, expires_at)
        return 1, window_seconds
    new_count = entry[0] + 1
    _LOCAL_RATE_COUNTERS[key] = (new_count, entry[1])
    return new_count, max(1, int(entry[1] - now))


async def get_counter_status(key: str) -> tuple[int, int]:
    """Return (current_count, ttl_seconds_remaining); fail closed (503) in production if Redis unreachable."""
    try:
        client = get_async_redis_client()
        raw = await client.get(key)
        count = int(raw) if raw is not None else 0
        ttl = int(await client.ttl(key)) if count > 0 else 0
        return count, max(0, ttl)
    except Exception as exc:
        settings = get_settings()
        if settings.env == "production" and settings.rate_limit_fail_closed:
            logger.error("Redis unavailable during rate-limit check in production: %s", exc)
            raise HTTPException(status_code=503, detail="Rate limiter service unavailable") from exc
        return _local_get_count(key)


async def increment_counter(key: str, window_seconds: int) -> tuple[int, int]:
    """Increment counter with fixed-window TTL; fail closed (503) in production if Redis unreachable."""
    try:
        client = get_async_redis_client()
        count = int(await client.incr(key))
        if count == 1:
            await client.expire(key, window_seconds)
        ttl = int(await client.ttl(key))
        return count, ttl if ttl > 0 else window_seconds
    except Exception as exc:
        settings = get_settings()
        if settings.env == "production" and settings.rate_limit_fail_closed:
            logger.error("Redis unavailable during rate-limit increment in production: %s", exc)
            raise HTTPException(status_code=503, detail="Rate limiter service unavailable") from exc
        return _local_incr(key, window_seconds)


async def reset_counter(key: str) -> None:
    _LOCAL_RATE_COUNTERS.pop(key, None)
    try:
        await get_async_redis_client().delete(key)
    except Exception:
        pass


async def enforce_rate_limit(
    key: str,
    *,
    max_requests: int,
    window_seconds: int,
    detail: str = "Too many requests; please retry later",
) -> int:
    """Increment request counter and raise HTTP 429 with Retry-After when limit is exceeded."""
    count, ttl = await increment_counter(key, window_seconds)
    if count > max_requests:
        raise HTTPException(
            status_code=429,
            detail=detail,
            headers={"Retry-After": str(ttl)},
        )
    return count


async def assert_not_locked_out(
    key: str,
    *,
    max_failures: int,
    detail: str = "Too many failed attempts; please retry later",
) -> None:
    """Raise HTTP 429 with Retry-After if recorded failure count has reached max_failures."""
    count, ttl = await get_counter_status(key)
    if count >= max_failures:
        raise HTTPException(
            status_code=429,
            detail=detail,
            headers={"Retry-After": str(max(1, ttl))},
        )
