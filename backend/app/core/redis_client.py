from __future__ import annotations

import logging

import redis.asyncio as aioredis

from app.core.config import get_settings

logger = logging.getLogger("poshan_setu.redis")

_ASYNC_REDIS_URL: str | None = None
_ASYNC_REDIS_CLIENT: aioredis.Redis | None = None


def get_async_redis_client() -> aioredis.Redis:
    """Return the shared redis.asyncio client synchronized with Settings.redis_url."""
    global _ASYNC_REDIS_URL, _ASYNC_REDIS_CLIENT
    target_url = get_settings().redis_url
    if _ASYNC_REDIS_CLIENT is None or target_url != _ASYNC_REDIS_URL:
        _ASYNC_REDIS_URL = target_url
        _ASYNC_REDIS_CLIENT = aioredis.from_url(
            target_url,
            max_connections=20,
            socket_connect_timeout=0.15,
            socket_timeout=0.15,
        )
    return _ASYNC_REDIS_CLIENT


async def ping_async_redis() -> str:
    """Probe Redis readiness; returns 'ok', 'degraded' (non-prod fallback), or 'error'."""
    settings = get_settings()
    try:
        pong = await get_async_redis_client().ping()
        if pong:
            return "ok"
    except Exception as exc:
        logger.warning("Async Redis ping failed (%s).", exc)
    return "error" if settings.env == "production" else "degraded"


async def close_async_redis() -> None:
    """Close shared async Redis client cleanly during application shutdown."""
    global _ASYNC_REDIS_CLIENT
    if _ASYNC_REDIS_CLIENT is not None:
        try:
            await _ASYNC_REDIS_CLIENT.aclose()
        except Exception as exc:
            logger.debug("Error closing async Redis client: %s", exc)
        _ASYNC_REDIS_CLIENT = None
