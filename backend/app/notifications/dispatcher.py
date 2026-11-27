from __future__ import annotations

from typing import Any, Literal
from pydantic import BaseModel, ConfigDict
from sqlalchemy.ext.asyncio import AsyncSession

from app.notifications.firewall import assert_no_pii_in_text, assert_no_pii_in_template_vars
from app.notifications.templates import render_template
from app.shared.clock import get_now
from app.shared.enums import UrgencyTier
from app.shared.notification_dto import NotificationRequestDTO, SafeTemplateVars
from app.shared.notify_stub import NotificationDispatcherProtocol, StubNotificationDispatcher

_DISPATCH_LOG: list[dict[str, Any]] = []


class SafeNotificationPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    pseudonym_id: str
    template_code: str
    language: Literal["en", "hi", "mr", "gon"] = "mr"
    urgency: UrgencyTier = UrgencyTier.ROUTINE
    awc_name: str = ""
    village_name: str = ""
    visit_window: str = ""
    action_summary: str = ""
    deep_link: str | None = None
    sla_deadline: str | None = None
    recipient_user_id: str | None = None
    channel_preference: Literal["SMS", "WHATSAPP", "PUSH"] = "SMS"


async def render_and_dispatch_notification(
    db: AsyncSession | None,
    payload: SafeNotificationPayload,
    dispatcher: NotificationDispatcherProtocol | None = None,
) -> dict[str, Any]:
    """Validate PII firewall, render localized template, and dispatch via NotificationDispatcherProtocol."""
    assert_no_pii_in_template_vars(payload)

    rendered_body = render_template(
        payload.template_code,
        payload.language,
        payload.model_dump(),
    )
    assert_no_pii_in_text(rendered_body, field_name="rendered_body")

    shared_vars = SafeTemplateVars(
        pseudonym_id=payload.pseudonym_id,
        urgency_tier=payload.urgency.value,
        sla_deadline=payload.sla_deadline,
        deep_link=payload.deep_link,
    )
    locale_for_dto: Literal["en", "mr", "hi"] = "mr" if payload.language == "gon" else payload.language

    req_dto = NotificationRequestDTO(
        recipient_user_id=payload.recipient_user_id,
        beneficiary_pseudonym_id=payload.pseudonym_id,
        channel_preference=payload.channel_preference,
        template_key=payload.template_code,
        locale=locale_for_dto,
        urgency=payload.urgency,
        template_vars=shared_vars,
    )

    active_dispatcher = dispatcher or StubNotificationDispatcher()
    notif_id = await active_dispatcher.dispatch(db, req_dto)

    record = {
        "notif_id": notif_id,
        "pseudonym_id": payload.pseudonym_id,
        "template_code": payload.template_code,
        "language": payload.language,
        "urgency": payload.urgency.value,
        "rendered_body": rendered_body,
        "dispatched_at": get_now().isoformat(),
    }
    _DISPATCH_LOG.append(record)
    return record
