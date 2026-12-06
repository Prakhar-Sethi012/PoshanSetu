from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field, field_validator


WatchActionType = Literal[
    "ISSUE_NOTICE",
    "APPROVE_RATION_OVERRIDE",
    "ASSIGN_RELIEF_WORKER",
    "ROUTE_TO_NRC_MO",
    "PAUSE_AUTO_ROUTING",
]


class WatchActionCreate(BaseModel):
    action_type: WatchActionType
    reason: str = Field(min_length=5, max_length=2000)
    awc_id: str | None = None
    case_id: str | None = None
    handover_id: str | None = None
    target_user_id: str | None = None
    paused_until: datetime | None = None

    @field_validator("reason")
    @classmethod
    def reason_must_be_nonempty(cls, value: str) -> str:
        value = value.strip()
        if len(value) < 5:
            raise ValueError("reason must contain at least 5 non-whitespace characters")
        return value


class IncentiveDecision(BaseModel):
    status: Literal["APPROVED", "HELD"]
    notes: str | None = Field(default=None, max_length=2000)

    @field_validator("notes")
    @classmethod
    def strip_notes(cls, value: str | None) -> str | None:
        return value.strip() if value is not None else None


class AwcCreate(BaseModel):
    awc_id: str = Field(min_length=1, max_length=80)
    awc_name: str = Field(min_length=1, max_length=200)
    village_lgd_code: str = Field(min_length=1, max_length=32)
    sector_id: str = Field(min_length=1, max_length=80)
    phc_id: str | None = Field(default=None, max_length=80)

    @field_validator("awc_id", "awc_name", "village_lgd_code", "sector_id", "phc_id")
    @classmethod
    def strip_text(cls, value: str | None) -> str | None:
        return value.strip() if value is not None else None


class AwcUpdate(BaseModel):
    awc_name: str | None = Field(default=None, min_length=1, max_length=200)
    sector_id: str | None = Field(default=None, min_length=1, max_length=80)
    phc_id: str | None = Field(default=None, max_length=80)
    village_lgd_code: str | None = Field(default=None, min_length=1, max_length=32)
    is_active: bool | None = None

    @field_validator("awc_name", "sector_id", "phc_id", "village_lgd_code")
    @classmethod
    def strip_text(cls, value: str | None) -> str | None:
        return value.strip() if value is not None else None


class StaffCreate(BaseModel):
    user_id: str = Field(min_length=1, max_length=100)
    role: str
    mobile: str = Field(min_length=5, max_length=20)
    full_name: str | None = Field(default=None, max_length=200)
    awc_id: str | None = Field(default=None, max_length=80)
    village_lgd_code: str | None = Field(default=None, max_length=32)
    sector_id: str | None = Field(default=None, max_length=80)
    phc_id: str | None = Field(default=None, max_length=80)
    initial_mpin: str = Field(pattern=r"^\d{4}$")


class StaffUpdate(BaseModel):
    awc_id: str | None = Field(default=None, max_length=80)
    village_lgd_code: str | None = Field(default=None, max_length=32)
    sector_id: str | None = Field(default=None, max_length=80)
    full_name: str | None = Field(default=None, max_length=200)
    mobile: str | None = Field(default=None, min_length=5, max_length=20)
    is_active: bool | None = None


class MpinReset(BaseModel):
    new_mpin: str = Field(pattern=r"^\d{4}$")
