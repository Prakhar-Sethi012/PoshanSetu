import os
from celery import Celery
from celery.schedules import crontab

REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")

celery_app = Celery(
    "poshan_setu",
    broker=REDIS_URL,
    backend=REDIS_URL,
    include=["app.cases.tasks", "app.handovers.tasks"],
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
    },
)
