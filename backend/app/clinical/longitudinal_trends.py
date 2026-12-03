from __future__ import annotations

from collections.abc import Sequence
from datetime import date
from pydantic import BaseModel, Field

from app.quality.validators import WHO_DAYS_PER_MONTH
from app.shared.enums import CareLevel, ClinicalFlag, POST_DISCHARGE_VISIT_DAYS


class PriorClinicalVisit(BaseModel):
    measurement_date: date
    weight_kg: float
    height_cm: float | None = None
    whz: float | None = None
    muac_cm: float | None = None


class PostDischargeContext(BaseModel):
    discharge_date: date
    discharge_weight_kg: float
    target_weight_kg: float | None = None


class LongitudinalTrendResult(BaseModel):
    flags: list[ClinicalFlag] = Field(default_factory=list)
    upgrade_to_express_lane: bool = False
    recommended_care_level: CareLevel | None = None


def evaluate_longitudinal_trends(
    *,
    current_date: date,
    current_weight_kg: float,
    current_whz: float | None,
    current_muac_cm: float | None,
    age_months: float,
    oedema_grade: str = "NONE",
    prior_visits: Sequence[PriorClinicalVisit] = (),
    post_discharge: PostDischargeContext | None = None,
) -> LongitudinalTrendResult:
    """Evaluate EW-1/2/3 Early-Warning trends and Post-Discharge Relapse (pure deterministic)."""
    ordered = sorted(
        (p for p in prior_visits if p.measurement_date < current_date),
        key=lambda p: p.measurement_date,
    )

    flags: list[ClinicalFlag] = []
    upgrade_to_express = False
    recommended_care_level: CareLevel | None = None

    # EW-1: 2 consecutive monthly weighings with flat or declining weight
    if len(ordered) >= 2:
        w2, w1, w0 = ordered[-2].weight_kg, ordered[-1].weight_kg, current_weight_kg
        if w0 <= w1 and w1 <= w2:
            flags.append(ClinicalFlag.FALTERING_WEIGHT_2M)
    elif age_months < 6.0 and len(ordered) == 1:
        days = max(1, (current_date - ordered[-1].measurement_date).days)
        if days >= 20:
            monthly_gain = (current_weight_kg - ordered[-1].weight_kg) * (WHO_DAYS_PER_MONTH / days)
            if monthly_gain < 0.5:
                flags.append(ClinicalFlag.FALTERING_WEIGHT_2M)

    # EW-2: Acute WHZ drop >= 0.5 SD within <= 60 days (or >= 1.0 SD across consecutive visits)
    if current_whz is not None and ordered:
        acute_drop = any(
            p.whz is not None
            and ((current_date - p.measurement_date).days <= 60 and (p.whz - current_whz) >= 0.5)
            for p in ordered
        )
        consec_drop = (
            ordered[-1].whz is not None and (ordered[-1].whz - current_whz) >= 1.0
        )
        if acute_drop or consec_drop:
            flags.append(ClinicalFlag.ACUTE_WHZ_DROP)

    # EW-3: Stagnant MAM across >= 3 consecutive monthly weighings OR weight gain < 5 g/kg/day over >= 28 days
    stagnant_consecutive = (
        current_whz is not None
        and current_whz < -2.0
        and len(ordered) >= 2
        and all(p.whz is not None and p.whz < -2.0 for p in ordered[-2:])
    )
    is_mam_now = (current_whz is not None and -3.0 <= current_whz < -2.0) or (
        current_muac_cm is not None and 11.5 <= current_muac_cm < 12.5
    )
    slow_mam_gain = False
    if is_mam_now:
        prior_28d = [
            p
            for p in ordered
            if (current_date - p.measurement_date).days >= 28 and p.weight_kg > 0
        ]
        if prior_28d:
            ref_point = prior_28d[-1]
            days_elapsed = (current_date - ref_point.measurement_date).days
            gain_g_per_kg_day = ((current_weight_kg - ref_point.weight_kg) * 1000.0) / (
                ref_point.weight_kg * days_elapsed
            )
            if gain_g_per_kg_day < 5.0:
                slow_mam_gain = True
    if stagnant_consecutive or slow_mam_gain:
        flags.append(ClinicalFlag.STAGNANT_MAM)

    # Post-Discharge Relapse loop (Days 15, 30, 45, 60)
    if post_discharge is not None:
        days_since_discharge = (current_date - post_discharge.discharge_date).days
        if 0 <= days_since_discharge <= max(POST_DISCHARGE_VISIT_DAYS):
            oedema_norm = oedema_grade.strip().upper() if oedema_grade else "NONE"
            weight_loss_pct = (
                (post_discharge.discharge_weight_kg - current_weight_kg)
                / post_discharge.discharge_weight_kg
                if post_discharge.discharge_weight_kg > 0
                else 0.0
            )
            relapsed = (
                (current_whz is not None and current_whz < -3.0)
                or (current_muac_cm is not None and current_muac_cm < 11.5)
                or oedema_norm in {"+", "++", "+++"}
                or weight_loss_pct > 0.05
            )
            if relapsed:
                flags.append(ClinicalFlag.POST_DISCHARGE_RELAPSE)
                upgrade_to_express = True
                recommended_care_level = CareLevel.EXPRESS_LANE_NRC

    if flags and recommended_care_level is None:
        recommended_care_level = CareLevel.AT_RISK_EARLY_WARNING

    return LongitudinalTrendResult(
        flags=flags,
        upgrade_to_express_lane=upgrade_to_express,
        recommended_care_level=recommended_care_level,
    )
