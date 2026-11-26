from datetime import datetime, timedelta, timezone
import os
import redis

_REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")
_TIME_WARP_KEY = "demo:time_offset_seconds"


def get_now() -> datetime:
    """Single source of truth for UTC time across FastAPI and Celery."""
    base = datetime.now(timezone.utc)
    if os.getenv("DEMO_TIME_WARP", "false").lower() != "true":
        return base
    try:
        client = redis.Redis.from_url(_REDIS_URL, socket_connect_timeout=0.2)
        offset = client.get(_TIME_WARP_KEY)
        if offset:
            return base + timedelta(seconds=int(offset))
    except Exception:
        pass
    return base
