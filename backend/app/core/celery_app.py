from celery import Celery
from celery.schedules import crontab
from app.core.config import get_settings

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
    },
)
