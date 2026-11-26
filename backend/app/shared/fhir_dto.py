from datetime import date
from typing import Literal
from pydantic import BaseModel


class MaternalBirthRecordDTO(BaseModel):
    source_ref: str
    record_type: Literal["MATERNAL", "BIRTH"]
    awc_id: str
    mother_name: str | None = None
    lmp_date: date | None = None
    edd_date: date | None = None
    gestational_week: int | None = None
    hb_g_dl: float | None = None
    anc_weight_kg: float | None = None
    ifa_compliant: bool | None = None
    delivery_date: date | None = None
    birth_weight_kg: float | None = None
    gestational_age_weeks: int | None = None
    facility_id: str | None = None
