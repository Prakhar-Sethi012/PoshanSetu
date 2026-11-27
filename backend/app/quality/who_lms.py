from __future__ import annotations

import csv
from datetime import date
from functools import lru_cache
import math
from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, Field

REFERENCE_DIR = Path(__file__).resolve().parents[2] / "data" / "reference"

AGE_CUTOFF_24M_DAYS = 731
MAX_WHO_AGE_DAYS = 1826
POSTURE_ADJUSTMENT_CM = 0.7

WFL_MIN_CM = 45.0
WFL_MAX_CM = 110.0
WFH_MIN_CM = 65.0
WFH_MAX_CM = 120.0

_AGE_INDICATORS = ("wfa", "lhfa", "bfa")
_LENHEI_INDICATORS = ("wfl", "wfh")
_SEX_KEYS = ("boys", "girls")

LmsTriple = tuple[float, float, float]


class WhoZScoreResult(BaseModel):
    """Output of the pure-Python WHO 2006 LMS anthropometric Z-score calculation."""

    whz: float | None = None
    waz: float | None = None
    haz: float | None = None
    baz: float | None = None
    age_days: int
    adjusted_lenhei_cm: float | None = None
    posture_adjusted: bool = False
    out_of_bounds: list[str] = Field(default_factory=list)


def _normalize_sex(sex: str) -> Literal["boys", "girls"]:
    token = sex.strip().upper()
    if token in {"M", "BOY", "BOYS", "MALE", "1"}:
        return "boys"
    if token in {"F", "GIRL", "GIRLS", "FEMALE", "2"}:
        return "girls"
    raise ValueError(f"Unsupported sex value: {sex!r}")


def _normalize_posture(posture: str | None) -> Literal["RECUMBENT", "STANDING"] | None:
    if posture is None:
        return None
    token = posture.strip().upper()
    if not token:
        return None
    if token in {"RECUMBENT", "LENGTH", "SUPINE", "L"}:
        return "RECUMBENT"
    if token in {"STANDING", "HEIGHT", "H"}:
        return "STANDING"
    raise ValueError(f"Unsupported posture value: {posture!r}")


def _load_csv_rows(path: Path, key_col: str) -> list[tuple[float, float, float, float]]:
    if not path.exists():
        raise FileNotFoundError(f"Missing WHO LMS reference CSV: {path}")
    rows: list[tuple[float, float, float, float]] = []
    with path.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        for row in reader:
            rows.append(
                (
                    float(row[key_col]),
                    float(row["L"]),
                    float(row["M"]),
                    float(row["S"]),
                )
            )
    return rows


@lru_cache(maxsize=1)
def _load_lms_tables() -> dict[str, Any]:
    """Load and cache all 10 WHO 2006 LMS tables in memory."""
    age_tables: dict[str, dict[int, LmsTriple]] = {}
    lenhei_tables: dict[str, dict[int, LmsTriple]] = {}
    raw_rows: dict[str, tuple[str, list[list[float]]]] = {}

    for indicator in _AGE_INDICATORS:
        for sex_key in _SEX_KEYS:
            table_name = f"{indicator}_{sex_key}"
            rows = _load_csv_rows(REFERENCE_DIR / f"{table_name}.csv", "age_days")
            age_tables[table_name] = {int(round(k)): (l_val, m_val, s_val) for k, l_val, m_val, s_val in rows}
            raw_rows[table_name] = (
                "age_days",
                [[int(round(k)), l_val, m_val, s_val] for k, l_val, m_val, s_val in rows],
            )

    for indicator in _LENHEI_INDICATORS:
        key_col = "length_cm" if indicator == "wfl" else "height_cm"
        for sex_key in _SEX_KEYS:
            table_name = f"{indicator}_{sex_key}"
            rows = _load_csv_rows(REFERENCE_DIR / f"{table_name}.csv", key_col)
            lenhei_tables[table_name] = {
                int(round(k * 10)): (l_val, m_val, s_val) for k, l_val, m_val, s_val in rows
            }
            raw_rows[table_name] = (
                key_col,
                [[k, l_val, m_val, s_val] for k, l_val, m_val, s_val in rows],
            )

    return {
        "age_tables": age_tables,
        "lenhei_tables": lenhei_tables,
        "raw_rows": raw_rows,
    }


def _interpolate_lenhei_lms(
    table: dict[int, LmsTriple],
    lenhei_cm: float,
    min_cm: float,
    max_cm: float,
) -> LmsTriple:
    """Lookup L, M, S by adjusted length/height with linear interpolation between 0.1 cm grid steps."""
    if lenhei_cm < min_cm - 1e-9 or lenhei_cm > max_cm + 1e-9:
        raise ValueError(f"Length/height {lenhei_cm} cm outside WHO bounds [{min_cm}, {max_cm}]")

    clamped = min(max(lenhei_cm, min_cm), max_cm)
    tenths = clamped * 10.0
    min_t = int(round(min_cm * 10))
    max_t = int(round(max_cm * 10))

    low_t = max(min_t, min(max_t, math.floor(tenths)))
    high_t = max(min_t, min(max_t, math.ceil(tenths)))

    if low_t == high_t:
        return table[low_t]

    alpha = tenths - low_t
    l0, m0, s0 = table[low_t]
    l1, m1, s1 = table[high_t]
    return (
        l0 + alpha * (l1 - l0),
        m0 + alpha * (m1 - m0),
        s0 + alpha * (s1 - s0),
    )


def _sd_cutoff(l_val: float, m_val: float, s_val: float, k: float) -> float:
    if abs(l_val) < 1e-9:
        return m_val * math.exp(k * s_val)
    return m_val * ((1.0 + k * l_val * s_val) ** (1.0 / l_val))


def compute_lms_zscore(value: float, l_val: float, m_val: float, s_val: float) -> float:
    """Compute WHO 2006 Box-Cox Z-score with mandatory |Z| > 3 SD23 linear tail restriction."""
    if value <= 0 or math.isnan(value) or math.isinf(value):
        raise ValueError(f"Measurement value must be positive and finite; got {value!r}")

    if abs(l_val) < 1e-9:
        z = math.log(value / m_val) / s_val
    else:
        z = (((value / m_val) ** l_val) - 1.0) / (s_val * l_val)

    if z > 3.0:
        sd2pos = _sd_cutoff(l_val, m_val, s_val, 2.0)
        sd3pos = _sd_cutoff(l_val, m_val, s_val, 3.0)
        z = 3.0 + (value - sd3pos) / (sd3pos - sd2pos)
    elif z < -3.0:
        sd2neg = _sd_cutoff(l_val, m_val, s_val, -2.0)
        sd3neg = _sd_cutoff(l_val, m_val, s_val, -3.0)
        z = -3.0 + (value - sd3neg) / (sd2neg - sd3neg)

    rounded = round(z, 2)
    return 0.0 if rounded == 0.0 else rounded


def adjust_height_for_posture(
    height_cm: float,
    age_days: int,
    posture: str | None = None,
) -> tuple[float, bool]:
    """Apply WHO 0.7 cm posture conversion when measurement posture mismatches age (<731d vs >=731d)."""
    norm_posture = _normalize_posture(posture)
    if norm_posture is None:
        return round(height_cm, 4), False

    if age_days < AGE_CUTOFF_24M_DAYS and norm_posture == "STANDING":
        return round(height_cm + POSTURE_ADJUSTMENT_CM, 4), True
    if age_days >= AGE_CUTOFF_24M_DAYS and norm_posture == "RECUMBENT":
        return round(height_cm - POSTURE_ADJUSTMENT_CM, 4), True
    return round(height_cm, 4), False


def calculate_who_zscores(
    sex: str,
    weight_kg: float,
    height_cm: float | None = None,
    posture: str | None = None,
    dob: date | None = None,
    measurement_date: date | None = None,
    age_days: int | None = None,
) -> WhoZScoreResult:
    """Calculate WHO 2006 WHZ, WAZ, HAZ, and BAZ with posture adjustment and SD23 tail restriction."""
    sex_key = _normalize_sex(sex)

    if age_days is None:
        if dob is None or measurement_date is None:
            raise ValueError("Provide either age_days or both dob and measurement_date")
        age_days = (measurement_date - dob).days

    if age_days < 0:
        raise ValueError(f"age_days cannot be negative: {age_days}")
    if weight_kg <= 0 or math.isnan(weight_kg) or math.isinf(weight_kg):
        raise ValueError(f"weight_kg must be positive and finite; got {weight_kg!r}")

    tables = _load_lms_tables()
    age_tables: dict[str, dict[int, LmsTriple]] = tables["age_tables"]
    lenhei_tables: dict[str, dict[int, LmsTriple]] = tables["lenhei_tables"]

    out_of_bounds: list[str] = []
    age_in_bounds = 0 <= age_days <= MAX_WHO_AGE_DAYS
    if not age_in_bounds:
        out_of_bounds.append("AGE_OUT_OF_BOUNDS")

    waz: float | None = None
    if age_in_bounds:
        l_wfa, m_wfa, s_wfa = age_tables[f"wfa_{sex_key}"][age_days]
        waz = compute_lms_zscore(weight_kg, l_wfa, m_wfa, s_wfa)

    if height_cm is None:
        return WhoZScoreResult(
            whz=None,
            waz=waz,
            haz=None,
            baz=None,
            age_days=age_days,
            adjusted_lenhei_cm=None,
            posture_adjusted=False,
            out_of_bounds=out_of_bounds,
        )

    if height_cm <= 0 or math.isnan(height_cm) or math.isinf(height_cm):
        raise ValueError(f"height_cm must be positive and finite; got {height_cm!r}")

    adjusted_lenhei_cm, posture_adjusted = adjust_height_for_posture(
        height_cm=height_cm,
        age_days=age_days,
        posture=posture,
    )

    haz: float | None = None
    baz: float | None = None
    if age_in_bounds:
        l_lhfa, m_lhfa, s_lhfa = age_tables[f"lhfa_{sex_key}"][age_days]
        haz = compute_lms_zscore(adjusted_lenhei_cm, l_lhfa, m_lhfa, s_lhfa)

        height_m = adjusted_lenhei_cm / 100.0
        bmi = weight_kg / (height_m * height_m)
        l_bfa, m_bfa, s_bfa = age_tables[f"bfa_{sex_key}"][age_days]
        baz = compute_lms_zscore(bmi, l_bfa, m_bfa, s_bfa)

    whz: float | None = None
    if age_days < AGE_CUTOFF_24M_DAYS:
        min_cm, max_cm, table_name = WFL_MIN_CM, WFL_MAX_CM, f"wfl_{sex_key}"
    else:
        min_cm, max_cm, table_name = WFH_MIN_CM, WFH_MAX_CM, f"wfh_{sex_key}"

    if adjusted_lenhei_cm < min_cm - 1e-9 or adjusted_lenhei_cm > max_cm + 1e-9:
        out_of_bounds.append("HEIGHT_OUT_OF_WHZ_BOUNDS")
    else:
        l_whz, m_whz, s_whz = _interpolate_lenhei_lms(
            lenhei_tables[table_name],
            adjusted_lenhei_cm,
            min_cm,
            max_cm,
        )
        whz = compute_lms_zscore(weight_kg, l_whz, m_whz, s_whz)

    return WhoZScoreResult(
        whz=whz,
        waz=waz,
        haz=haz,
        baz=baz,
        age_days=age_days,
        adjusted_lenhei_cm=adjusted_lenhei_cm,
        posture_adjusted=posture_adjusted,
        out_of_bounds=out_of_bounds,
    )


@lru_cache(maxsize=1)
def get_compressed_lms_bundle() -> dict[str, Any]:
    """Return all 10 WHO 2006 LMS tables in a compact JSON-serializable bundle for offline PWA caching."""
    tables = _load_lms_tables()
    raw_rows: dict[str, tuple[str, list[list[float]]]] = tables["raw_rows"]
    return {
        "standard": "WHO_2006_CHILD_GROWTH",
        "age_cutoff_24m_days": AGE_CUTOFF_24M_DAYS,
        "max_age_days": MAX_WHO_AGE_DAYS,
        "posture_adjustment_cm": POSTURE_ADJUSTMENT_CM,
        "bounds": {
            "wfl_cm": [WFL_MIN_CM, WFL_MAX_CM],
            "wfh_cm": [WFH_MIN_CM, WFH_MAX_CM],
        },
        "columns": ["key", "L", "M", "S"],
        "tables": {
            name: {"key_name": key_name, "rows": rows}
            for name, (key_name, rows) in raw_rows.items()
        },
    }
