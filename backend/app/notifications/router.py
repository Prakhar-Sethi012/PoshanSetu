from __future__ import annotations

import json
from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import require_demo_mode
from app.notifications.dispatcher import (
    _MOCK_SMS_OUTBOX_KEY,
    SafeNotificationPayload,
    get_local_demo_outbox,
    render_and_dispatch_notification,
)
from app.notifications.templates import TEMPLATES
from app.shared.audit_stub import log_audit_event
from app.shared.auth_stub import Principal, require_role
from app.shared.clock import get_redis_client
from app.shared.db import get_db
from app.shared.enums import Role

router = APIRouter(tags=["webhooks"])
demo_outbox_router = APIRouter(
    tags=["demo-sms-outbox"],
    dependencies=[Depends(require_demo_mode)],
)


@router.get("/status", dependencies=[Depends(require_role())])
async def webhooks_status() -> dict[str, str]:
    return {"module": "notifications", "status": "ok"}


@router.get("/templates", dependencies=[Depends(require_role())])
async def list_notification_templates() -> dict[str, list[str]]:
    return {code: sorted(langs.keys()) for code, langs in TEMPLATES.items()}


@router.post("/dispatch-safe")
async def dispatch_safe_notification(
    payload: SafeNotificationPayload,
    db: AsyncSession | None = Depends(get_db),
    principal: Principal = Depends(
        require_role(Role.AWW, Role.ASHA, Role.SUPERVISOR, Role.PHC_MO, Role.CDPO)
    ),
) -> dict[str, Any]:
    session = db if isinstance(db, AsyncSession) else None
    actor = principal.user_id if isinstance(principal, Principal) else "system-notifications"
    try:
        res = await render_and_dispatch_notification(session, payload)
        if session is not None:
            await log_audit_event(
                session,
                actor_id=actor,
                action="NOTIFICATION_DISPATCH_SAFE",
                target_id=payload.pseudonym_id,
                payload={"template_code": payload.template_code, "urgency": payload.urgency.value},
            )
            await session.commit()
        return res
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@demo_outbox_router.get("")
async def mock_sms_outbox_list(
    db: AsyncSession | None = Depends(get_db),
) -> dict[str, object]:
    """Return mock SMS previews + recent zero-PII notification_logs entries for demo mode."""
    session = db if isinstance(db, AsyncSession) else None
    messages: list[dict[str, Any]] = []
    seen_ids: set[str] = set()

    try:
        client = get_redis_client()
        raw_items = client.lrange(_MOCK_SMS_OUTBOX_KEY, 0, 49)
        for item in raw_items or []:
            parsed = json.loads(item.decode("utf-8") if isinstance(item, bytes) else item)
            nid = str(parsed.get("notif_id") or "")
            if nid and nid not in seen_ids:
                seen_ids.add(nid)
                messages.append(parsed)
    except Exception:
        pass

    for item in get_local_demo_outbox():
        nid = str(item.get("notif_id") or "")
        if nid and nid not in seen_ids:
            seen_ids.add(nid)
            messages.append(item)

    if session is not None:
        db_rows = (
            await session.execute(
                text(
                    """
                    SELECT notif_id, recipient_user_id, beneficiary_pseudonym_id,
                           channel, template_key, locale, urgency,
                           rendered_body, delivery_status, created_at
                    FROM clinical_core.notification_logs
                    ORDER BY created_at DESC
                    LIMIT 50
                    """
                )
            )
        ).mappings().all()
        for row in db_rows:
            nid = str(row["notif_id"])
            if nid not in seen_ids:
                seen_ids.add(nid)
                messages.append(
                    {
                        "notif_id": nid,
                        "recipient_user_id": row["recipient_user_id"],
                        "beneficiary_pseudonym_id": row["beneficiary_pseudonym_id"],
                        "channel": row["channel"],
                        "template_key": row["template_key"],
                        "locale": row["locale"],
                        "urgency": row["urgency"],
                        "rendered_body": row["rendered_body"],
                        "delivery_status": row["delivery_status"],
                        "created_at": row["created_at"].isoformat() if row["created_at"] else None,
                    }
                )

    return {"module": "mock-sms-outbox", "status": "ok", "messages": messages[:50]}
