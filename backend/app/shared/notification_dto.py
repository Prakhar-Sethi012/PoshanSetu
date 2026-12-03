from typing import Literal
from pydantic import BaseModel, ConfigDict
from app.shared.enums import UrgencyTier


class SafeTemplateVars(BaseModel):
    """Hard PII firewall: child_name, mother_name, or diagnosis_text fail Pydantic validation."""
    model_config = ConfigDict(extra="forbid")

    pseudonym_id: str | None = None
    urgency_tier: str | None = None
    sla_deadline: str | None = None
    deep_link: str | None = None
    otp_code: str | None = None
    ack_url: str | None = None
    item_count: int | None = None
    cap_bypassed: bool | None = None


class NotificationRequestDTO(BaseModel):
    model_config = ConfigDict(extra="forbid")

    recipient_user_id: str | None = None
    beneficiary_pseudonym_id: str | None = None
    channel_preference: Literal["SMS", "WHATSAPP", "PUSH"] = "SMS"
    template_key: str
    locale: Literal["en", "mr", "hi"] = "mr"
    urgency: UrgencyTier = UrgencyTier.ROUTINE
    template_vars: SafeTemplateVars


def mask_otp_in_body(rendered_body: str, otp_code: str | None) -> str:
    """Mask otp_code before writing notification_logs.rendered_body to PostgreSQL."""
    if not otp_code:
        return rendered_body
    return rendered_body.replace(otp_code, "******")
