from datetime import datetime, timedelta, timezone
import logging
import os
import time
import redis
from app.core.config import get_settings

logger = logging.getLogger("poshan_setu.clock")

_TIME_WARP_KEY = "demo:time_offset_seconds"

_REDIS_URL = get_settings().redis_url
_REDIS_POOL = redis.ConnectionPool.from_url(
    _REDIS_URL,
    max_connections=10,
    socket_connect_timeout=0.15,
    socket_timeout=0.15,
)
_REDIS_CLIENT = redis.Redis(connection_pool=_REDIS_POOL)
_LOCAL_TIME_OFFSET_SECONDS: int = 0
_REDIS_FAILURE_COOLDOWN_SECONDS = 60.0
_redis_retry_after: float = 0.0


def get_redis_client() -> redis.Redis:
    """Return a shared Redis client synced with current Settings.redis_url."""
    global _REDIS_URL, _REDIS_POOL, _REDIS_CLIENT
    target_url = get_settings().redis_url
    if target_url != _REDIS_URL:
        _REDIS_URL = target_url
        _REDIS_POOL = redis.ConnectionPool.from_url(
            _REDIS_URL,
            max_connections=10,
            socket_connect_timeout=0.15,
            socket_timeout=0.15,
        )
        _REDIS_CLIENT = redis.Redis(connection_pool=_REDIS_POOL)
    return _REDIS_CLIENT


def get_time_offset_seconds() -> int:
    """Read current Demo Time-Warp offset in seconds from Redis, falling back locally if unreachable."""
    global _redis_retry_after
    if os.getenv("DISABLE_REDIS_TIME_WARP") == "1":
        return _LOCAL_TIME_OFFSET_SECONDS
    now_mono = time.monotonic()
    if now_mono < _redis_retry_after:
        return _LOCAL_TIME_OFFSET_SECONDS
    try:
        offset = _REDIS_CLIENT.get(_TIME_WARP_KEY)
        return int(offset) if offset else 0
    except Exception as exc:
        _redis_retry_after = now_mono + _REDIS_FAILURE_COOLDOWN_SECONDS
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


def reset_redis_cooldown() -> None:
    """Clear the cached Redis failure cooldown (used after config changes or in tests)."""
    global _redis_retry_after
    _redis_retry_after = 0.0


def reset_time_offset() -> int:
    """Reset the virtual Time-Warp offset back to 0 seconds."""
    global _LOCAL_TIME_OFFSET_SECONDS
    _LOCAL_TIME_OFFSET_SECONDS = 0
    reset_redis_cooldown()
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
    global _redis_retry_after
    base = datetime.now(timezone.utc)
    if os.getenv("DISABLE_REDIS_TIME_WARP") == "1":
        return base
    settings = get_settings()
    if not settings.demo_time_warp or settings.env not in {"demo", "development"}:
        return base
    now_mono = time.monotonic()
    if now_mono < _redis_retry_after:
        return base + timedelta(seconds=_LOCAL_TIME_OFFSET_SECONDS) if _LOCAL_TIME_OFFSET_SECONDS else base
    try:
        offset = get_redis_client().get(_TIME_WARP_KEY)
        if offset:
            return base + timedelta(seconds=int(offset))
        return base
    except Exception as exc:
        _redis_retry_after = now_mono + _REDIS_FAILURE_COOLDOWN_SECONDS
        logger.warning(
            "DEMO_TIME_WARP Redis lookup failed (%s); falling back to system UTC.",
            exc,
        )
        if _LOCAL_TIME_OFFSET_SECONDS:
            return base + timedelta(seconds=_LOCAL_TIME_OFFSET_SECONDS)
    return base
