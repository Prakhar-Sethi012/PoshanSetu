from typing import Any, Literal
from pydantic import BaseModel, Field, model_validator

from app.shared.auth_stub import Principal
from app.shared.enums import Role


_ID_PATTERN = r"^[A-Za-z0-9_.:-]+$"


class DemoSwitchRoleRequest(BaseModel):
    role: Role
    scope_id: str | None = Field(default=None, max_length=64, pattern=_ID_PATTERN)
    persona_id: str | None = Field(default=None, max_length=64, pattern=_ID_PATTERN)


class DemoSwitchRoleResponse(BaseModel):
    access_token: str
    token_type: Literal["bearer"] = "bearer"
    principal: Principal
    now_utc: str


class DemoTimeWarpRequest(BaseModel):
    preset: Literal["+2h", "+48h", "+7d"] | None = None
    delta_hours: float | None = Field(default=None, gt=0, le=720)

    @model_validator(mode="after")
    def _require_preset_or_delta(self) -> "DemoTimeWarpRequest":
        if self.preset is None and self.delta_hours is None:
            raise ValueError("Either preset ('+2h', '+48h', '+7d') or delta_hours must be provided")
        return self


class DemoTimeWarpResponse(BaseModel):
    previous_now_utc: str
    new_now_utc: str
    offset_seconds: int
    triggered_escalations: list[dict[str, Any]]
    overdue_post_discharge_tasks: list[dict[str, Any]]
    expired_handovers: int
    flagged_awws: list[dict[str, Any]]


class DemoResetResponse(BaseModel):
    status: str
    now_utc: str
    offset_seconds: int
    seed_hook_invoked: bool
