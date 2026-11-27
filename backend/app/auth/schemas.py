from datetime import datetime
from typing import Any, Literal
from uuid import UUID
from pydantic import BaseModel, Field
from app.shared.enums import Role


class LoginRequest(BaseModel):
    phone_or_login: str
    mpin: str = Field(min_length=4, max_length=4, pattern=r"^\d{4}$")


class OfflineVerifierPayload(BaseModel):
    mpin_salt: str
    verifier_hash: str
    algorithm: Literal["PBKDF2-HMAC-SHA256"] = "PBKDF2-HMAC-SHA256"
    iterations: int


class PrincipalWithPrefs(BaseModel):
    user_id: str
    role: Role
    awc_id: str | None = None
    village_lgd_code: str | None = None
    sector_id: str | None = None
    block_id: str | None = None
    phc_id: str | None = None
    district_id: str | None = None
    preferred_locale: str = "mr"


class TokenResponse(BaseModel):
    access_token: str
    token_type: Literal["bearer"] = "bearer"
    expires_in: int
    refresh_token: str
    principal: PrincipalWithPrefs
    offline_verifier: OfflineVerifierPayload | None = None


class RefreshRequest(BaseModel):
    refresh_token: str | None = None


class LogoutRequest(BaseModel):
    refresh_token: str | None = None


class OutboxEventItem(BaseModel):
    client_event_id: UUID
    event_type: Literal[
        "CONSENT_OFFLINE_WITNESS",
        "HANDOVER_OFFLINE_CONFIRM",
        "MEASUREMENT_REMEASURE",
        "CASE_CLOSURE_PROOF",
    ]
    captured_at_device_utc: datetime
    payload: dict[str, Any]


class OutboxBatchRequest(BaseModel):
    events: list[OutboxEventItem]


class OutboxEventResult(BaseModel):
    client_event_id: UUID
    status: Literal["APPLIED", "DUPLICATE_SKIPPED", "CONFLICT"]
    detail: str


class OutboxBatchResponse(BaseModel):
    results: list[OutboxEventResult]
