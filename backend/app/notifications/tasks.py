from __future__ import annotations

import asyncio
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.celery_app import celery_app
from app.notifications.digest import flush_queued_digests
from app.shared.db import AsyncSessionLocal, engine


async def run_flush_notification_digests(
    db: AsyncSession,
    *,
    recipient_user_id: str | None = None,
    dry_run: bool = False,
) -> dict[str, Any]:
    """Scheduled worker entrypoint to bundle and flush all queued digest notifications."""
    res = await flush_queued_digests(
        db,
        recipient_user_id=recipient_user_id,
        dry_run=dry_run,
        actor_user_id="system-digest-beat",
    )
    return res.model_dump()


async def _run_with_db(coro_fn, *args, **kwargs) -> dict[str, Any]:
    try:
        async with AsyncSessionLocal() as db:
            return await coro_fn(db, *args, **kwargs)
    finally:
        await engine.dispose()


@celery_app.task(name="app.notifications.tasks.flush_notification_digests")
def flush_notification_digests() -> dict[str, Any]:
    return asyncio.run(_run_with_db(run_flush_notification_digests))
