from __future__ import annotations

from typing import Any
from fastapi import APIRouter, HTTPException

from app.notifications.dispatcher import (
    SafeNotificationPayload,
    render_and_dispatch_notification,
)
from app.notifications.templates import TEMPLATES

router = APIRouter(tags=["webhooks"])
demo_outbox_router = APIRouter(tags=["demo-sms-outbox"])


@router.get("/status")
async def webhooks_status() -> dict[str, str]:
    return {"module": "notifications", "status": "ok"}


@router.get("/templates")
async def list_notification_templates() -> dict[str, list[str]]:
    return {code: sorted(langs.keys()) for code, langs in TEMPLATES.items()}


@router.post("/dispatch-safe")
async def dispatch_safe_notification(payload: SafeNotificationPayload) -> dict[str, Any]:
    try:
        return await render_and_dispatch_notification(None, payload)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@demo_outbox_router.get("")
async def mock_sms_outbox_stub() -> dict[str, object]:
    return {"module": "mock-sms-outbox", "status": "ok", "messages": []}
