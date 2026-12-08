from __future__ import annotations

from collections.abc import Sequence
from typing import Literal
from pydantic import BaseModel, Field

from app.shared.enums import CareLevel, ClinicalFlag

CanonicalOedemaGrade = Literal["NONE", "+", "++", "+++"]

_OEDEMA_GRADE_MAP: dict[str, CanonicalOedemaGrade] = {
    "NONE": "NONE",
    "NO": "NONE",
    "SLIGHT": "+",
    "MILD": "+",
    "+": "+",
    "MODERATE": "++",
    "++": "++",
    "SEVERE": "+++",
    "+++": "+++",
}


def normalize_oedema_grade(value: str | None) -> CanonicalOedemaGrade:
    """Map clinical 4-level oedema terms (NONE/No, SLIGHT/+, MODERATE/++, SEVERE/+++) to DB codes."""
    if value is None:
        return "NONE"
    norm = value.strip().upper()
    if not norm:
        return "NONE"
    mapped = _OEDEMA_GRADE_MAP.get(norm)
    if mapped is None:
        raise ValueError(
            "oedema_grade must be one of NONE (No), SLIGHT (+), MODERATE (++), or SEVERE (+++)"
        )
    return mapped


class Protocol2023Assessment(BaseModel):
    tier1_flags: list[ClinicalFlag] = Field(default_factory=list)
    care_level: CareLevel = CareLevel.ROUTINE_AWC
    danger_signs: list[str] = Field(default_factory=list)
    appetite_test_dose_g: float | None = None
    appetite_test_passed: bool | None = None
    requires_express_lane: bool = False


def get_appetite_test_thresholds(weight_kg: float) -> tuple[float, float]:
    """Return (offered_feed_g, minimum_required_g) using the 2023 MWCD-MoHFW 75% cutoff."""
    if weight_kg < 5.0:
        offered_feed_g = 15.0
    elif weight_kg < 10.0:
        offered_feed_g = 30.0
    else:
        offered_feed_g = 45.0
    minimum_required_g = round(offered_feed_g * 0.75, 2)
    return offered_feed_g, minimum_required_g


def evaluate_appetite_test(
    weight_kg: float,
    age_months: float,
    consumed_g: float,
) -> tuple[float, bool]:
    """Weight-stratified RUTF Appetite Test (6-59m only; infants < 6m never receive RUTF)."""
    if age_months < 6.0:
        return 0.0, False

    _, minimum_required_g = get_appetite_test_thresholds(weight_kg)
    return minimum_required_g, consumed_g >= minimum_required_g


def evaluate_child_protocol_2023(
    *,
    age_months: float,
    weight_kg: float,
    whz: float | None,
    waz: float | None,
    haz: float | None,
    muac_cm: float | None = None,
    oedema_grade: str = "NONE",
    feeding_difficulty_flag: bool = False,
    danger_signs: Sequence[str] = (),
    temperature_c: float | None = None,
    appetite_consumed_g: float | None = None,
    appetite_test_passed: bool | None = None,
) -> Protocol2023Assessment:
    """Pure 2023 MWCD-MoHFW Tier 1 clinical classification for children 0-59 months."""
    active_danger_signs: list[str] = []
    for sign in danger_signs:
        cleaned = sign.strip().upper()
        if cleaned and cleaned not in active_danger_signs:
            active_danger_signs.append(cleaned)

    oedema_norm = normalize_oedema_grade(oedema_grade)
    if oedema_norm in {"++", "+++"} and "BILATERAL_OEDEMA_SEVERE" not in active_danger_signs:
        active_danger_signs.append("BILATERAL_OEDEMA_SEVERE")
    if feeding_difficulty_flag and "FEEDING_DIFFICULTY" not in active_danger_signs:
        active_danger_signs.append("FEEDING_DIFFICULTY")
    if temperature_c is not None:
        if temperature_c >= 38.5 and "HIGH_FEVER" not in active_danger_signs:
            active_danger_signs.append("HIGH_FEVER")
        elif temperature_c < 35.5 and "HYPOTHERMIA" not in active_danger_signs:
            active_danger_signs.append("HYPOTHERMIA")

    dose_g: float | None = None
    effective_appetite_passed: bool | None = None
    if age_months >= 6.0:
        if appetite_consumed_g is not None:
            dose_g, effective_appetite_passed = evaluate_appetite_test(
                weight_kg, age_months, appetite_consumed_g
            )
        elif appetite_test_passed is not None:
            dose_g = evaluate_appetite_test(weight_kg, age_months, 0.0)[0]
            effective_appetite_passed = appetite_test_passed

    has_oedema = oedema_norm in {"+", "++", "+++"}
    if age_months < 6.0:
        # Infants < 6m: never use MUAC
        is_sam = (
            (whz is not None and whz < -3.0)
            or has_oedema
            or (
                feeding_difficulty_flag
                and ((whz is not None and whz < -2.0) or bool(active_danger_signs))
            )
        )
        is_mam = (not is_sam) and (whz is not None and -3.0 <= whz < -2.0)
    else:
        is_sam = (
            (whz is not None and whz < -3.0)
            or (muac_cm is not None and muac_cm < 11.5)
            or has_oedema
        )
        is_mam = (not is_sam) and (
            (whz is not None and -3.0 <= whz < -2.0)
            or (muac_cm is not None and 11.5 <= muac_cm < 12.5)
        )

    flags: list[ClinicalFlag] = []
    requires_express_lane = False
    care_level = CareLevel.ROUTINE_AWC

    if is_sam:
        if active_danger_signs or (effective_appetite_passed is False) or (age_months < 6.0):
            flags.append(ClinicalFlag.SAM_COMPLICATED)
            care_level = CareLevel.EXPRESS_LANE_NRC
            requires_express_lane = True
        else:
            flags.append(ClinicalFlag.SAM_UNCOMPLICATED)
            care_level = CareLevel.SAM_UNCOMPLICATED_AWC_PHC
    elif is_mam:
        flags.append(ClinicalFlag.MAM)
        care_level = CareLevel.MAM_SUW_MONITORING

    if waz is not None:
        if waz < -3.0:
            flags.append(ClinicalFlag.SUW)
            if care_level == CareLevel.ROUTINE_AWC:
                care_level = CareLevel.MAM_SUW_MONITORING
        elif waz < -2.0:
            flags.append(ClinicalFlag.MUW)

    if haz is not None and haz < -2.0:
        flags.append(ClinicalFlag.STUNTED)

    if not flags:
        flags.append(ClinicalFlag.NORMAL)

    return Protocol2023Assessment(
        tier1_flags=flags,
        care_level=care_level,
        danger_signs=active_danger_signs,
        appetite_test_dose_g=dose_g,
        appetite_test_passed=effective_appetite_passed,
        requires_express_lane=requires_express_lane,
    )
