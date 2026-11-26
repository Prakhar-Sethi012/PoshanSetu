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
    socket_connect_timeout=0.5,
    socket_timeout=0.5,
)
_REDIS_CLIENT = redis.Redis(connection_pool=_REDIS_POOL)


def get_redis_client() -> redis.Redis:
    """Return the module-level shared Redis client backed by the singleton ConnectionPool."""
    return _REDIS_CLIENT


def get_now() -> datetime:
    """Single source of truth for UTC time across FastAPI and Celery."""
    base = datetime.now(timezone.utc)
    if os.getenv("DEMO_TIME_WARP", "false").lower() != "true":
        return base
    try:
        offset = _REDIS_CLIENT.get(_TIME_WARP_KEY)
        if offset:
            return base + timedelta(seconds=int(offset))
    except Exception as exc:
        logger.warning(
            "DEMO_TIME_WARP Redis lookup failed (%s); falling back to system UTC.",
            exc,
        )
    return base
