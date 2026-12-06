from datetime import date
from typing import Literal

from pydantic import BaseModel, Field


VaccineCode = Literal[
    "BCG",
    "OPV_0",
    "HEP_B_BIRTH",
    "OPV_1",
    "PENTA_1",
    "ROTA_1",
    "IPV_1",
    "PENTA_2",
    "ROTA_2",
    "PENTA_3",
    "IPV_2",
    "MR_1",
    "MR_2",
    "DPT_BOOSTER",
    "TD_1",
    "TD_2",
]


class ImmunizationRecordWrite(BaseModel):
    pseudonym_id: str = Field(min_length=1, max_length=100)
    vaccine_code: VaccineCode
    dose_number: int = Field(default=1, ge=1)
    due_date: date | None = None
    status: Literal["ADMINISTERED", "MISSED", "CONTRAINDICATED", "DUE"]
    administered_date: date | None = None
    batch_number: str | None = Field(default=None, max_length=100)
    facility_or_awc_id: str | None = Field(default=None, max_length=100)
    notes: str | None = Field(default=None, max_length=2000)
