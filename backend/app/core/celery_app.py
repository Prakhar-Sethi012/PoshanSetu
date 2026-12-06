import asyncio
from datetime import date

from celery import Celery
from celery.schedules import crontab
from sqlalchemy import update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.identity.models import Beneficiary
from app.shared.audit_stub import log_audit_event
from app.shared.auth_stub import set_system_rls_context
from app.shared.clock import get_now
from app.shared.db import AsyncSessionLocal

REDIS_URL = get_settings().redis_url

celery_app = Celery(
    "poshan_setu",
    broker=REDIS_URL,
    backend=REDIS_URL,
    include=["app.cases.tasks", "app.handovers.tasks", "app.quality.tasks", "app.notifications.tasks"],
)

celery_app.conf.update(
    timezone="UTC",
    enable_utc=True,
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    broker_connection_retry_on_startup=False,
    beat_schedule={
        "build-nightly-worklists": {
            "task": "app.cases.tasks.build_nightly_worklists",
            "schedule": crontab(hour=23, minute=30),  # 05:00 IST daily
        },
        "sla-watchdog-15m": {
            "task": "app.cases.tasks.sla_watchdog",
            "schedule": 900.0,
        },
        "handover-anticollusion-1h": {
            "task": "app.handovers.tasks.handover_anticollusion_check",
            "schedule": 3600.0,
        },
        "compute-nightly-awc-quality-scores": {
            "task": "app.quality.tasks.compute_nightly_awc_quality_scores",
            "schedule": crontab(hour=23, minute=45),  # 05:15 IST nightly
        },
        "flush-notification-digests": {
            "task": "app.notifications.tasks.flush_notification_digests",
            "schedule": float(get_settings().digest_flush_interval_minutes * 60),
        },
        "age-out-children-over-6y": {
            "task": "app.core.celery_app.age_out_children_over_6y",
            "schedule": crontab(hour=0, minute=0),
        },
    },
)


async def run_age_out_children_over_6y(db: AsyncSession) -> int:
    now = get_now()
    today = now.date()
    try:
        cutoff = today.replace(year=today.year - 6)
    except ValueError:
        cutoff = date(today.year - 6, today.month, 28)
    await set_system_rls_context(db)
    result = await db.execute(
        update(Beneficiary)
        .where(
            Beneficiary.beneficiary_type == "CHILD",
            Beneficiary.status == "ACTIVE",
            Beneficiary.dob <= cutoff,
        )
        .values(status="AGED_OUT", aged_out_at=now, updated_at=now)
    )
    aged_out_count = result.rowcount or 0
    await log_audit_event(
        db,
        "SYSTEM",
        "CHILDREN_AGED_OUT_OVER_6Y",
        f"age-out:{today.isoformat()}",
        {"aged_out_count": aged_out_count, "cutoff_date": cutoff},
    )
    await db.commit()
    return aged_out_count


@celery_app.task(name="app.core.celery_app.age_out_children_over_6y")
def age_out_children_over_6y() -> int:
    async def execute_job() -> int:
        async with AsyncSessionLocal() as db:
            return await run_age_out_children_over_6y(db)

    return asyncio.run(execute_job())
