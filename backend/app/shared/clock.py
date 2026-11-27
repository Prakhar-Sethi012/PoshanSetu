from datetime import datetime, timedelta, timezone
import logging
import os
import redis

logger = logging.getLogger("poshan_setu.clock")

_REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")
_TIME_WARP_KEY = "demo:time_offset_seconds"

_REDIS_POOL = redis.ConnectionPool.from_url(
    _REDIS_URL,
    max_connections=10,
    socket_connect_timeout=0.15,
    socket_timeout=0.15,
)
_REDIS_CLIENT = redis.Redis(connection_pool=_REDIS_POOL)
_LOCAL_TIME_OFFSET_SECONDS: int = 0


def get_redis_client() -> redis.Redis:
    """Return the module-level shared Redis client backed by the singleton ConnectionPool."""
    return _REDIS_CLIENT


def get_time_offset_seconds() -> int:
    """Read current Demo Time-Warp offset in seconds from Redis, falling back locally if unreachable."""
    try:
        offset = _REDIS_CLIENT.get(_TIME_WARP_KEY)
        return int(offset) if offset else 0
    except Exception as exc:
        logger.warning(
            "DEMO_TIME_WARP Redis lookup failed (%s); falling back to process-local offset.",
            exc,
        )
        return _LOCAL_TIME_OFFSET_SECONDS


def advance_time_offset(delta_seconds: int) -> int:
    """Advance the virtual Time-Warp clock by delta_seconds in Redis and local fallback."""
    global _LOCAL_TIME_OFFSET_SECONDS
    delta = int(delta_seconds)
    _LOCAL_TIME_OFFSET_SECONDS += delta
    try:
        new_val = int(_REDIS_CLIENT.incrby(_TIME_WARP_KEY, delta))
        _LOCAL_TIME_OFFSET_SECONDS = new_val
        return new_val
    except Exception as exc:
        logger.warning(
            "DEMO_TIME_WARP Redis advance failed (%s); tracking offset locally (%ss).",
            exc,
            _LOCAL_TIME_OFFSET_SECONDS,
        )
        return _LOCAL_TIME_OFFSET_SECONDS


def reset_time_offset() -> int:
    """Reset the virtual Time-Warp offset back to 0 seconds."""
    global _LOCAL_TIME_OFFSET_SECONDS
    _LOCAL_TIME_OFFSET_SECONDS = 0
    try:
        _REDIS_CLIENT.set(_TIME_WARP_KEY, 0)
    except Exception as exc:
        logger.warning(
            "DEMO_TIME_WARP Redis reset failed (%s); local offset reset to 0.",
            exc,
        )
    return 0


def get_now() -> datetime:
    """Single source of truth for UTC time across FastAPI and Celery."""
    base = datetime.now(timezone.utc)
    if os.getenv("DEMO_TIME_WARP", "false").lower() != "true":
        return base
    try:
        offset = _REDIS_CLIENT.get(_TIME_WARP_KEY)
        if offset:
            return base + timedelta(seconds=int(offset))
        return base
    except Exception as exc:
        logger.warning(
            "DEMO_TIME_WARP Redis lookup failed (%s); falling back to system UTC.",
            exc,
        )
        if _LOCAL_TIME_OFFSET_SECONDS:
            return base + timedelta(seconds=_LOCAL_TIME_OFFSET_SECONDS)
    return base
