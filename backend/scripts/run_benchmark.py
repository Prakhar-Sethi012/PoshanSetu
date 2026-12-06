"""Controlled ground-truth evaluation benchmark for PoshanSetu.

Runs purely in memory (zero DB writes) against PoshanSetu's real backend engines:
  1. Ingestion parser & validator (`parse_poshan_csv_bytes`)
  2. Splink probabilistic deduplication (`_build_splink_settings` + DuckDB Linker)
  3. WHO LMS + EW-1/2/3 clinical rule engine (`evaluate_clinical_measurement`)
  4. Alert generation latency (`time.perf_counter`)

Run from backend/:
    .\\.venv\\Scripts\\python.exe -m scripts.run_benchmark
"""

from __future__ import annotations

import os

os.environ.setdefault("DISABLE_REDIS_TIME_WARP", "1")

import csv
from datetime import date, datetime, timedelta, timezone
import io
import json
from pathlib import Path
import random
import time
from typing import Any

import pandas as pd
from splink import DuckDBAPI, Linker, block_on

from app.clinical.engine import ClinicalMeasurementRequest, evaluate_clinical_measurement
from app.clinical.longitudinal_trends import PriorClinicalVisit
from app.identity.crypto import compute_phonetic_surname
from app.identity.splink_engine import REVIEW_QUEUE_MIN_THRESHOLD, _build_splink_settings
from app.ingestion.parsers import parse_poshan_csv_bytes
from app.shared.enums import ClinicalFlag

_SEED = 20261206
_REPORT_PATH = Path(__file__).resolve().parent.parent / "benchmark_report.json"

_EARLY_WARNING_OR_RISK_FLAGS = {
    ClinicalFlag.FALTERING_WEIGHT_2M.value,
    ClinicalFlag.ACUTE_WHZ_DROP.value,
    ClinicalFlag.STAGNANT_MAM.value,
    ClinicalFlag.MAM.value,
    ClinicalFlag.SAM_UNCOMPLICATED.value,
    ClinicalFlag.SAM_COMPLICATED.value,
}


def _benchmark_ingestion(rng: random.Random) -> dict[str, Any]:
    """Feed 200 messy CSV rows (192 valid + 8 malformed) through parse_poshan_csv_bytes."""
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(
        [
            "awc_id",
            "source_child_ref",
            "child_name",
            "mother_name",
            "dob",
            "sex",
            "measurement_date",
            "weight_kg",
            "height_cm",
            "muac_cm",
            "oedema_grade",
        ]
    )
    base_date = date(2026, 11, 15)
    valid_count = 192
    for i in range(valid_count):
        dob = base_date - timedelta(days=rng.randint(240, 1400))
        writer.writerow(
            [
                "AWC-GDC-001",
                f"BM-CH-{i:04d}",
                f"Child {i}",
                f"Mother {i}",
                dob.isoformat(),
                "F" if i % 2 == 0 else "M",
                base_date.isoformat(),
                round(rng.uniform(8.2, 13.5), 2),
                round(rng.uniform(72.0, 96.0), 1),
                round(rng.uniform(12.8, 15.2), 1),
                "NONE",
            ]
        )

    malformed_rows = [
        ["", "BAD-01", "Bad One", "Mom", "2024-01-01", "F", "2026-11-15", "9.0", "75", "13.5", "NONE"],
        ["AWC-GDC-001", "BAD-02", "Bad Two", "Mom", "2024-01-01", "X", "2026-11-15", "9.0", "75", "13.5", "NONE"],
        ["AWC-GDC-001", "BAD-03", "Bad Three", "Mom", "not-a-date", "M", "2026-11-15", "9.0", "75", "13.5", "NONE"],
        ["AWC-GDC-001", "BAD-04", "Bad Four", "Mom", "2024-01-01", "M", "2026-11-15", "-4.5", "75", "13.5", "NONE"],
        ["AWC-GDC-001", "BAD-05", "Bad Five", "Mom", "2024-01-01", "F", "2026-11-15", "9.0", "not-num", "13.5", "NONE"],
        ["AWC-GDC-001", "", "Bad Six", "Mom", "2024-01-01", "F", "2026-11-15", "9.0", "75", "13.5", "NONE"],
        ["AWC-GDC-001", "BAD-07", "Bad Seven", "Mom", "2024-01-01", "M", "bad-mdate", "9.0", "75", "13.5", "NONE"],
        ["AWC-GDC-001", "BAD-08", "Bad Eight", "Mom", "2024-01-01", "F", "2026-11-15", "9.0", "75", "13.5", "INVALID_OEDEMA"],
    ]
    for mr in malformed_rows:
        writer.writerow(mr)

    parsed, rejected = parse_poshan_csv_bytes(buf.getvalue().encode("utf-8"))
    accepted = len(parsed)
    isolated = len(rejected)
    return {
        "total_rows": valid_count + len(malformed_rows),
        "valid_input_rows": valid_count,
        "malformed_input_rows": len(malformed_rows),
        "accepted_rows": accepted,
        "rejected_rows": isolated,
        "valid_ingestion_rate_pct": round(100.0 * min(accepted, valid_count) / valid_count, 1),
        "malformed_isolation_rate_pct": round(
            100.0 * min(isolated, len(malformed_rows)) / len(malformed_rows), 1
        ),
    }


def _typo_drift(rng: random.Random, s: str) -> str:
    if len(s) < 4:
        return s
    idx = rng.randint(1, len(s) - 2)
    return s[:idx] + s[idx + 1] + s[idx] + s[idx + 2 :]


def _benchmark_splink(rng: random.Random) -> dict[str, Any]:
    """Run 150 distinct children + 30 injected migrant duplicates through Splink."""
    first_names = [
        "Aarav", "Ananya", "Vihaan", "Diya", "Rohan", "Kavya", "Arjun", "Meera",
        "Kabir", "Saanvi", "Ishaan", "Nisha", "Aditya", "Priya", "Kiran", "Pooja",
        "Tanmay", "Sneha", "Devansh", "Ritu", "Nikhil", "Shruti", "Pranav", "Neha",
        "Siddharth", "komal", "Yash", "Pallavi", "Omkar", "Vaishali",
    ]
    mother_firsts = [
        "Savita", "Sunita", "Laxmi", "Rekha", "Geeta", "Anita", "Mangala", "Sushila",
        "Archana", "Kalpana", "Vandana", "Usha", "Seema", "Manisha", "Pushpa", "Asha",
        "Lata", "Shobha", "Kanta", "Meena", "Ranjana", "Smita", "Nanda",
    ]
    surnames = [
        "Meshram", "Madavi", "Atram", "Gedam", "Kumre", "Uikey", "Netam", "Gawande",
        "Pendor", "Kowe", "Soyam", "Tekam", "Borkar", "Dhurve", "Maraskolhe", "Sidam",
        "Warkhade", "Khandate", "Talandi", "Bansod", "Chaudhari",
    ]
    blocks = ["GDC-BLK-01", "GDC-BLK-02", "GDC-BLK-03", "GDC-BLK-04", "GDC-BLK-05"]
    records: list[dict[str, Any]] = []
    ground_truth_pairs: set[tuple[str, str]] = set()

    for i in range(150):
        fn = f"{first_names[i % len(first_names)].capitalize()}{i // len(first_names) or ''}"
        ln = surnames[(i * 5) % len(surnames)]
        mf = mother_firsts[(i * 7) % len(mother_firsts)]
        full_name = f"{fn} {ln}"
        mother = f"{mf} {ln}"
        dob = date(2021, 1, 1) + timedelta(days=i * 11)
        phone_last4 = f"{1000 + (i * 53) % 8999:04d}"
        sex = "F" if i % 2 == 0 else "M"
        blk = blocks[i % len(blocks)]
        uid = f"CHILD-{i:03d}"
        records.append(
            {
                "unique_id": uid,
                "first_name": fn.lower(),
                "child_name": full_name.lower(),
                "mother_name": mother.lower(),
                "dob": dob.isoformat(),
                "dob_year": dob.year,
                "block_id": blk,
                "phonetic_surname": compute_phonetic_surname(full_name),
                "phone_last4": phone_last4,
                "sex": sex,
            }
        )
        if i < 30:
            dup_uid = f"DUP-{i:03d}"
            drifted_fn = _typo_drift(rng, fn)
            drifted_full = f"{drifted_fn} {ln}"
            records.append(
                {
                    "unique_id": dup_uid,
                    "first_name": drifted_fn.lower(),
                    "child_name": drifted_full.lower(),
                    "mother_name": mother.lower(),
                    "dob": dob.isoformat(),
                    "dob_year": dob.year,
                    "block_id": blk,
                    "phonetic_surname": compute_phonetic_surname(drifted_full),
                    "phone_last4": phone_last4,
                    "sex": sex,
                }
            )
            ground_truth_pairs.add(tuple(sorted((uid, dup_uid))))

    df = pd.DataFrame(records)
    settings = _build_splink_settings()
    db_api = DuckDBAPI()
    linker = Linker(db_api.register(df), settings, log_level="ERROR")
    preds_df = linker.inference.predict(
        threshold_match_probability=REVIEW_QUEUE_MIN_THRESHOLD
    ).as_pandas_dataframe()

    predicted_pairs: set[tuple[str, str]] = set()
    for _, row in preds_df.iterrows():
        pair = tuple(sorted((str(row["unique_id_l"]), str(row["unique_id_r"]))))
        predicted_pairs.add(pair)

    tp = len(predicted_pairs & ground_truth_pairs)
    fp = len(predicted_pairs - ground_truth_pairs)
    fn = len(ground_truth_pairs - predicted_pairs)
    precision = round(100.0 * tp / (tp + fp), 1) if (tp + fp) > 0 else 0.0
    recall = round(100.0 * tp / (tp + fn), 1) if (tp + fn) > 0 else 0.0
    return {
        "distinct_records": 150,
        "injected_duplicates": 30,
        "true_positives": tp,
        "false_positives": fp,
        "false_negatives": fn,
        "duplicate_precision_pct": precision,
        "duplicate_recall_pct": recall,
    }


def _benchmark_clinical_and_latency(rng: random.Random) -> dict[str, Any]:
    """Evaluate 50 faltering + 8 acute/oedema positive trajectories and 150 healthy trajectories."""
    base_today = date(2026, 11, 15)
    dob = base_today - timedelta(days=540)  # ~18m child

    tp = 0
    fn = 0
    fp = 0
    tn = 0
    lead_times: list[int] = []
    latencies_ms: list[float] = []

    # 50 true faltering -> SAM trajectories across 5 monthly visits
    for i in range(50):
        weights = [10.2, 9.9, 9.5, 9.0, 8.3]
        heights = [81.0, 81.2, 81.4, 81.5, 81.6]
        priors: list[PriorClinicalVisit] = []
        first_ew_date: date | None = None
        sam_date: date | None = None

        for step in range(5):
            vdate = base_today - timedelta(days=(4 - step) * 30)
            req = ClinicalMeasurementRequest(
                pseudonym_id=f"BM-POS-{i:03d}",
                awc_id="AWC-GDC-001",
                village_lgd_code="538401",
                measurement_id=f"M-POS-{i}-{step}",
                measurement_date=vdate,
                dob=dob,
                sex="M" if i % 2 == 0 else "F",
                weight_kg=round(weights[step] + rng.uniform(-0.05, 0.05), 2),
                height_cm=heights[step],
                muac_cm=13.2 if step < 4 else 11.3,
                oedema_grade="NONE",
                prior_visits=list(priors),
            )
            t0 = time.perf_counter()
            res = evaluate_clinical_measurement(req, reference_today=vdate)
            if len(latencies_ms) < 100:
                latencies_ms.append((time.perf_counter() - t0) * 1000.0)

            flags = {str(f) for f in res.tier1_flags}
            if first_ew_date is None and (flags & _EARLY_WARNING_OR_RISK_FLAGS):
                first_ew_date = vdate
            if sam_date is None and (
                ClinicalFlag.SAM_UNCOMPLICATED.value in flags
                or ClinicalFlag.SAM_COMPLICATED.value in flags
            ):
                sam_date = vdate

            priors.append(
                PriorClinicalVisit(
                    measurement_date=vdate,
                    weight_kg=req.weight_kg,
                    height_cm=req.height_cm,
                    whz=res.whz,
                    flags=list(flags),
                )
            )

        if first_ew_date is not None:
            tp += 1
            if sam_date is not None and sam_date >= first_ew_date:
                lead_times.append((sam_date - first_ew_date).days)
        else:
            fn += 1

    # 8 acute oedema / red-MUAC positive cases
    for i in range(8):
        req = ClinicalMeasurementRequest(
            pseudonym_id=f"BM-ACUTE-{i:03d}",
            awc_id="AWC-GDC-001",
            village_lgd_code="538401",
            measurement_id=f"M-ACUTE-{i}",
            measurement_date=base_today,
            dob=dob,
            sex="F",
            weight_kg=8.8,
            height_cm=80.0,
            muac_cm=11.1,
            oedema_grade="++" if i % 2 == 0 else "NONE",
        )
        t0 = time.perf_counter()
        res = evaluate_clinical_measurement(req, reference_today=base_today)
        if len(latencies_ms) < 100:
            latencies_ms.append((time.perf_counter() - t0) * 1000.0)
        flags = {str(f) for f in res.tier1_flags}
        if flags & _EARLY_WARNING_OR_RISK_FLAGS:
            tp += 1
        else:
            fn += 1

    # 150 healthy stable trajectories
    for i in range(150):
        priors = []
        flagged = False
        for step in range(4):
            vdate = base_today - timedelta(days=(3 - step) * 30)
            req = ClinicalMeasurementRequest(
                pseudonym_id=f"BM-NEG-{i:03d}",
                awc_id="AWC-GDC-001",
                village_lgd_code="538401",
                measurement_id=f"M-NEG-{i}-{step}",
                measurement_date=vdate,
                dob=dob,
                sex="M" if i % 2 == 0 else "F",
                weight_kg=round(10.5 + step * 0.25 + rng.uniform(-0.04, 0.04), 2),
                height_cm=round(80.5 + step * 0.8, 1),
                muac_cm=14.2,
                oedema_grade="NONE",
                prior_visits=list(priors),
            )
            t0 = time.perf_counter()
            res = evaluate_clinical_measurement(req, reference_today=vdate)
            if len(latencies_ms) < 100:
                latencies_ms.append((time.perf_counter() - t0) * 1000.0)
            flags = {str(f) for f in res.tier1_flags}
            if flags & _EARLY_WARNING_OR_RISK_FLAGS:
                flagged = True
            priors.append(
                PriorClinicalVisit(
                    measurement_date=vdate,
                    weight_kg=req.weight_kg,
                    height_cm=req.height_cm,
                    whz=res.whz,
                    flags=list(flags),
                )
            )
        if flagged:
            fp += 1
        else:
            tn += 1

    sorted_lat = sorted(latencies_ms)
    p95_idx = min(len(sorted_lat) - 1, int(0.95 * len(sorted_lat)))
    sensitivity = round(100.0 * tp / (tp + fn), 1) if (tp + fn) > 0 else 0.0
    fpr = round(100.0 * fp / (fp + tn), 1) if (fp + tn) > 0 else 0.0
    avg_lead = round(sum(lead_times) / len(lead_times), 1) if lead_times else 0.0
    avg_lat = round(sum(latencies_ms) / len(latencies_ms), 3) if latencies_ms else 0.0
    p95_lat = round(sorted_lat[p95_idx], 3) if sorted_lat else 0.0

    return {
        "positive_cohorts": 58,
        "negative_cohorts": 150,
        "true_positives": tp,
        "false_negatives": fn,
        "false_positives": fp,
        "true_negatives": tn,
        "risk_sensitivity_pct": sensitivity,
        "false_positive_rate_pct": fpr,
        "avg_early_warning_lead_time_days": avg_lead,
        "latency_samples": len(latencies_ms),
        "avg_alert_latency_ms": avg_lat,
        "p95_alert_latency_ms": p95_lat,
    }


def main() -> None:
    rng = random.Random(_SEED)
    ingestion = _benchmark_ingestion(rng)
    splink = _benchmark_splink(rng)
    clinical = _benchmark_clinical_and_latency(rng)

    report = {
        "available": True,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "seed": _SEED,
        "ingestion": ingestion,
        "deduplication": splink,
        "clinical_early_warning": clinical,
    }
    _REPORT_PATH.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")

    rows = [
        ("Valid Data Ingestion Rate", ">= 95.0%", f"{ingestion['valid_ingestion_rate_pct']}%", ingestion["valid_ingestion_rate_pct"] >= 95.0),
        ("Malformed Row Isolation", "100.0%", f"{ingestion['malformed_isolation_rate_pct']}%", ingestion["malformed_isolation_rate_pct"] == 100.0),
        ("Splink Duplicate Precision", ">= 90.0%", f"{splink['duplicate_precision_pct']}%", splink["duplicate_precision_pct"] >= 90.0),
        ("Splink Duplicate Recall", ">= 85.0%", f"{splink['duplicate_recall_pct']}%", splink["duplicate_recall_pct"] >= 85.0),
        ("Early-Warning Sensitivity", ">= 90.0%", f"{clinical['risk_sensitivity_pct']}%", clinical["risk_sensitivity_pct"] >= 90.0),
        ("False Positive Rate (FPR)", "<= 5.0%", f"{clinical['false_positive_rate_pct']}%", clinical["false_positive_rate_pct"] <= 5.0),
        ("Avg Early-Warning Lead Time", ">= 30.0 d", f"{clinical['avg_early_warning_lead_time_days']} d", clinical["avg_early_warning_lead_time_days"] >= 30.0),
        ("P95 Alert Latency", "< 60000 ms", f"{clinical['p95_alert_latency_ms']} ms", clinical["p95_alert_latency_ms"] < 60000.0),
    ]

    print("\n+---------------------------------+------------+-----------------+--------+")
    print("| Metric                          | Target KPI | Measured Result | Status |")
    print("+---------------------------------+------------+-----------------+--------+")
    for metric, target, measured, ok in rows:
        status = "PASS" if ok else "FAIL"
        print(f"| {metric:<31} | {target:<10} | {measured:<15} | {status:<6} |")
    print("+---------------------------------+------------+-----------------+--------+")
    print(f"Report written to {_REPORT_PATH}")


if __name__ == "__main__":
    main()
