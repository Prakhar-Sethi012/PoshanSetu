from __future__ import annotations

from datetime import date
import hashlib
from typing import Literal
from pydantic import BaseModel, Field

_ID_PATTERN = r"^[A-Za-z0-9_.:-]+$"

FEATURE_NAMES: tuple[str, ...] = (
    "whz",
    "waz",
    "haz",
    "age_months",
    "sex_binary",
    "whz_velocity_30d",
    "weight_velocity_30d",
    "consecutive_faltering_months",
    "prior_missed_followups",
    "prior_nrc_discharge_flag",
    "birth_lbw_flag",
    "maternal_anaemia_flag",
    "is_migrant_flag",
    "awc_quality_score",
    "distance_to_phc_km",
    "monsoon_season_flag",
)


class ChildMlFeatures(BaseModel):
    """Strictly non-PII numeric/categorical feature vector for Tier 2 LightGBM + SHAP."""

    pseudonym_id: str = Field(min_length=3, max_length=64, pattern=_ID_PATTERN)
    whz: float = Field(ge=-10.0, le=10.0)
    waz: float = Field(ge=-10.0, le=10.0)
    haz: float = Field(ge=-10.0, le=10.0)
    age_months: float = Field(ge=0.0, le=72.0)
    sex_binary: Literal[0, 1]
    whz_velocity_30d: float = Field(default=0.0, ge=-10.0, le=10.0)
    weight_velocity_30d: float = Field(default=0.0, ge=-20.0, le=20.0)
    consecutive_faltering_months: int = Field(default=0, ge=0, le=72)
    prior_missed_followups: int = Field(default=0, ge=0, le=100)
    prior_nrc_discharge_flag: Literal[0, 1] = 0
    birth_lbw_flag: Literal[0, 1] = 0
    maternal_anaemia_flag: Literal[0, 1] = 0
    is_migrant_flag: Literal[0, 1] = 0
    awc_quality_score: float = Field(default=85.0, ge=0.0, le=100.0)
    distance_to_phc_km: float = Field(default=5.0, ge=0.0, le=500.0)
    monsoon_season_flag: Literal[0, 1] = 0

    def to_feature_vector(self) -> list[float]:
        return [float(getattr(self, name)) for name in FEATURE_NAMES]


def estimate_distance_to_phc_km(village_lgd_code: str) -> float:
    """Deterministic per-village PHC distance proxy (2.0-25.9 km) from LGD code."""
    digest = hashlib.sha256(village_lgd_code.encode("utf-8")).hexdigest()
    bucket = int(digest[:4], 16) % 240
    return round(2.0 + bucket / 10.0, 1)


def is_monsoon_month(measurement_date: date) -> int:
    return 1 if measurement_date.month in (6, 7, 8, 9) else 0


def extract_features_from_history(
    *,
    pseudonym_id: str,
    sex: str,
    age_months: float,
    measurement_date: date,
    whz: float | None,
    waz: float | None,
    haz: float | None,
    current_weight_kg: float,
    prior_weights_and_whz: list[tuple[date, float, float | None]] = (),
    prior_missed_followups: int = 0,
    prior_nrc_discharge_flag: int = 0,
    birth_weight_kg: float | None = None,
    maternal_hb_g_dl: float | None = None,
    migration_status: str = "RESIDENT",
    awc_quality_score: float = 85.0,
    village_lgd_code: str = "538401",
) -> ChildMlFeatures:
    """Build ChildMlFeatures from longitudinal history without touching PII."""
    ordered = sorted(
        (v for v in prior_weights_and_whz if v[0] < measurement_date),
        key=lambda x: x[0],
    )

    whz_vel = 0.0
    wt_vel = 0.0
    faltering_streak = 0

    if ordered:
        prev_date, prev_wt, prev_whz = ordered[-1]
        days = max(1, (measurement_date - prev_date).days)
        # Clamp to the model's allowed range: two visits a day apart would
        # otherwise extrapolate to an impossible monthly speed and fail validation.
        wt_vel = round(max(-20.0, min(20.0, (current_weight_kg - prev_wt) * (30.4375 / days))), 3)
        if whz is not None and prev_whz is not None:
            whz_vel = round(max(-10.0, min(10.0, (whz - prev_whz) * (30.4375 / days))), 3)

        weights_seq = [w for _, w, _ in ordered] + [current_weight_kg]
        for w_prev, w_curr in zip(reversed(weights_seq[:-1]), reversed(weights_seq[1:])):
            if w_curr <= w_prev:
                faltering_streak += 1
            else:
                break

    return ChildMlFeatures(
        pseudonym_id=pseudonym_id,
        whz=float(whz if whz is not None else 0.0),
        waz=float(waz if waz is not None else 0.0),
        haz=float(haz if haz is not None else 0.0),
        age_months=round(age_months, 2),
        sex_binary=1 if sex.strip().upper() == "M" else 0,
        whz_velocity_30d=whz_vel,
        weight_velocity_30d=wt_vel,
        consecutive_faltering_months=faltering_streak,
        prior_missed_followups=prior_missed_followups,
        prior_nrc_discharge_flag=prior_nrc_discharge_flag,
        birth_lbw_flag=1 if (birth_weight_kg is not None and birth_weight_kg < 2.5) else 0,
        maternal_anaemia_flag=1 if (maternal_hb_g_dl is not None and maternal_hb_g_dl < 11.0) else 0,
        is_migrant_flag=1 if migration_status in {"MIGRANT_IN", "MIGRATED_OUT"} else 0,
        awc_quality_score=round(awc_quality_score, 2),
        distance_to_phc_km=estimate_distance_to_phc_km(village_lgd_code),
        monsoon_season_flag=is_monsoon_month(measurement_date),
    )
