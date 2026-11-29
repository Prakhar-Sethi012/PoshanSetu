from __future__ import annotations

import csv
from datetime import date, datetime
from functools import lru_cache
import io
from typing import Any, Literal
from uuid import UUID

from app.ingestion.schemas import ParsedChildRow
from app.shared.enums import MeasurementSource
from scripts.seed_gadchiroli import AwcNode, load_gadchiroli_awcs

_COLUMN_ALIASES: dict[str, str] = {
    "awc_id": "awc_id",
    "awc_code": "awc_id",
    "awc": "awc_id",
    "source_child_ref": "source_child_ref",
    "beneficiary_id": "source_child_ref",
    "child_id": "source_child_ref",
    "pt_id": "source_child_ref",
    "child_name": "child_name",
    "beneficiary_name": "child_name",
    "name": "child_name",
    "mother_name": "mother_name",
    "sex": "sex",
    "gender": "sex",
    "dob": "dob",
    "date_of_birth": "dob",
    "measurement_date": "measurement_date",
    "weighing_date": "measurement_date",
    "visit_date": "measurement_date",
    "weight_kg": "weight_kg",
    "weight": "weight_kg",
    "height_cm": "height_cm",
    "height": "height_cm",
    "length_cm": "height_cm",
    "posture": "posture",
    "muac_cm": "muac_cm",
    "muac": "muac_cm",
    "oedema_grade": "oedema_grade",
    "oedema": "oedema_grade",
    "feeding_difficulty_flag": "feeding_difficulty_flag",
    "feeding_difficulty": "feeding_difficulty_flag",
    "guardian_phone": "guardian_phone",
    "phone": "guardian_phone",
    "abha_raw": "abha_raw",
    "abha_id": "abha_raw",
    "abha": "abha_raw",
    "migration_status": "migration_status",
    "village_lgd_code": "village_lgd_code",
    "lgd_code": "village_lgd_code",
    "sector_id": "sector_id",
    "block_id": "block_id",
    "district_id": "district_id",
    "danger_signs": "danger_signs",
    "appetite_test_passed": "appetite_test_passed",
    "client_event_id": "client_event_id",
}


@lru_cache(maxsize=1)
def _awc_lookup() -> dict[str, AwcNode]:
    try:
        return {a.awc_id: a for a in load_gadchiroli_awcs()}
    except FileNotFoundError:
        return {}


def _parse_date(val: Any, field_name: str) -> date:
    if isinstance(val, datetime):
        return val.date()
    if isinstance(val, date):
        return val
    text_val = str(val or "").strip()
    if not text_val:
        raise ValueError(f"Missing required date field {field_name}")
    for fmt in ("%Y-%m-%d", "%d-%m-%Y", "%d/%m/%Y", "%Y/%m/%d"):
        try:
            return datetime.strptime(text_val, fmt).date()
        except ValueError:
            continue
    raise ValueError(f"Unparseable date for {field_name}: {text_val!r}")


def _parse_optional_float(val: Any) -> float | None:
    if val is None:
        return None
    s = str(val).strip()
    if s == "" or s.lower() in {"none", "null", "na", "n/a"}:
        return None
    return float(s)


def _parse_bool(val: Any, default: bool = False) -> bool:
    if val is None:
        return default
    if isinstance(val, bool):
        return val
    s = str(val).strip().lower()
    if s == "":
        return default
    return s in {"1", "true", "yes", "y"}


def _parse_optional_bool(val: Any) -> bool | None:
    if val is None:
        return None
    s = str(val).strip().lower()
    if s in {"", "none", "null", "na"}:
        return None
    if s in {"1", "true", "yes", "y", "pass", "passed"}:
        return True
    if s in {"0", "false", "no", "n", "fail", "failed"}:
        return False
    return None


def _normalize_row_dict(raw_row: dict[Any, Any]) -> dict[str, Any]:
    normalized: dict[str, Any] = {}
    for k, v in raw_row.items():
        if k is None:
            continue
        key = str(k).strip().lower().replace(" ", "_")
        canonical = _COLUMN_ALIASES.get(key)
        if canonical:
            normalized[canonical] = v
    return normalized


def parse_register_dicts(
    rows: list[dict[Any, Any]],
    default_source: MeasurementSource = MeasurementSource.REGISTER,
) -> tuple[list[ParsedChildRow], list[dict[str, Any]]]:
    """Parse raw dict rows into validated ParsedChildRow objects, capturing malformed rows cleanly."""
    parsed: list[ParsedChildRow] = []
    errors: list[dict[str, Any]] = []
    awc_map = _awc_lookup()

    for idx, raw_row in enumerate(rows, start=1):
        try:
            norm = _normalize_row_dict(raw_row)
            awc_id = str(norm.get("awc_id") or "").strip()
            source_ref = str(norm.get("source_child_ref") or "").strip()
            if not awc_id:
                raise ValueError("Missing mandatory awc_id")
            if not source_ref:
                raise ValueError("Missing mandatory source_child_ref / Beneficiary_ID")

            awc_meta = awc_map.get(awc_id)
            village_lgd = str(norm.get("village_lgd_code") or (awc_meta.village_lgd_code if awc_meta else "538401")).strip()
            sector_id = str(norm.get("sector_id") or (awc_meta.sector_id if awc_meta else "GDC-SEC-01")).strip()
            block_id = str(norm.get("block_id") or (awc_meta.block_id if awc_meta else "GDC-BLK-01")).strip()
            district_id = str(norm.get("district_id") or (awc_meta.district_id if awc_meta else "GDC")).strip()

            weight_raw = norm.get("weight_kg")
            if weight_raw is None or str(weight_raw).strip() == "":
                raise ValueError("Missing mandatory weight_kg")
            weight_kg = float(weight_raw)

            dob = _parse_date(norm.get("dob"), "dob")
            m_date = _parse_date(norm.get("measurement_date"), "measurement_date")

            abha_raw_val = norm.get("abha_raw")
            abha_clean = str(abha_raw_val).strip() if abha_raw_val is not None else ""
            abha_final = abha_clean if abha_clean and abha_clean.lower() not in {"none", "null", "na"} else None

            raw_danger = norm.get("danger_signs")
            if isinstance(raw_danger, list):
                danger_signs = [str(s).strip() for s in raw_danger if str(s).strip()]
            elif raw_danger:
                danger_signs = [s.strip() for s in str(raw_danger).split(",") if s.strip()]
            else:
                danger_signs = []

            oedema_raw = str(norm.get("oedema_grade") or "NONE").strip().upper()
            if oedema_raw in {"", "NO", "N", "FALSE", "0"}:
                oedema_raw = "NONE"

            parsed.append(
                ParsedChildRow(
                    row_index=idx,
                    awc_id=awc_id,
                    village_lgd_code=village_lgd,
                    sector_id=sector_id,
                    block_id=block_id,
                    district_id=district_id,
                    source_child_ref=source_ref,
                    child_name=str(norm.get("child_name") or f"Child {source_ref}").strip(),
                    mother_name=str(norm.get("mother_name") or f"Mother {source_ref}").strip(),
                    sex=str(norm.get("sex") or "").strip().upper(),
                    dob=dob,
                    measurement_date=m_date,
                    weight_kg=weight_kg,
                    height_cm=_parse_optional_float(norm.get("height_cm")),
                    posture=(str(norm["posture"]).strip().upper() if norm.get("posture") else None),
                    muac_cm=_parse_optional_float(norm.get("muac_cm")),
                    oedema_grade=oedema_raw,
                    feeding_difficulty_flag=_parse_bool(norm.get("feeding_difficulty_flag"), False),
                    guardian_phone=(str(norm["guardian_phone"]).strip() if norm.get("guardian_phone") else None),
                    abha_raw=abha_final,
                    migration_status=str(norm.get("migration_status") or "RESIDENT").strip().upper(),
                    source=default_source,
                    danger_signs=danger_signs,
                    appetite_test_passed=_parse_optional_bool(norm.get("appetite_test_passed")),
                    client_event_id=(
                        str(UUID(str(norm["client_event_id"]).strip()))
                        if norm.get("client_event_id")
                        else None
                    ),
                )
            )
        except Exception as exc:
            errors.append({"row_index": idx, "error": str(exc)})

    return parsed, errors


MAX_UPLOAD_BYTES = 10 * 1024 * 1024  # 10 MB hard upload cap
MAX_UPLOAD_ROWS = 5000
_ZIP_MAGIC = b"PK\x03\x04"


class UploadTooLargeError(ValueError):
    """Raised when uploaded file exceeds MAX_UPLOAD_BYTES."""


class UploadFormatError(ValueError):
    """Raised when uploaded file fails magic-byte, encoding, or row-cap validation."""


def sniff_poshan_file_format(raw_bytes: bytes, filename: str = "") -> Literal["xlsx", "csv"]:
    """Sniff file magic bytes (PK\\x03\\x04 for XLSX vs UTF-8 text CSV)."""
    if not raw_bytes:
        raise UploadFormatError("Uploaded file is empty")
    lower_name = (filename or "").lower()
    if raw_bytes.startswith(_ZIP_MAGIC):
        return "xlsx"
    if lower_name.endswith((".xlsx", ".xlsm")):
        raise UploadFormatError(
            "File has Excel extension but lacks valid XLSX ZIP magic bytes (PK\\x03\\x04)"
        )
    if b"\x00" in raw_bytes[:4096]:
        raise UploadFormatError("Binary non-CSV file uploaded; expected UTF-8 CSV or XLSX")
    try:
        raw_bytes.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise UploadFormatError(f"CSV file must be valid UTF-8 text: {exc}") from exc
    return "csv"


def parse_poshan_csv_bytes(
    raw_bytes: bytes,
    default_source: MeasurementSource = MeasurementSource.POSHAN_EXPORT,
) -> tuple[list[ParsedChildRow], list[dict[str, Any]]]:
    try:
        text_data = raw_bytes.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise UploadFormatError(f"CSV file must be valid UTF-8 text: {exc}") from exc
    if not text_data.strip():
        raise UploadFormatError("Uploaded CSV file is empty")
    reader = csv.DictReader(io.StringIO(text_data))
    rows: list[dict[Any, Any]] = []
    for row in reader:
        rows.append(row)
        if len(rows) > MAX_UPLOAD_ROWS:
            raise UploadFormatError(
                f"CSV exceeds maximum allowed row limit ({MAX_UPLOAD_ROWS} rows)"
            )
    if not rows:
        raise UploadFormatError("Uploaded CSV contains no data rows")
    return parse_register_dicts(rows, default_source=default_source)


def parse_poshan_xlsx_bytes(
    raw_bytes: bytes,
    default_source: MeasurementSource = MeasurementSource.POSHAN_EXPORT,
) -> tuple[list[ParsedChildRow], list[dict[str, Any]]]:
    import zipfile
    import openpyxl

    if not raw_bytes.startswith(_ZIP_MAGIC):
        raise UploadFormatError("Invalid XLSX magic bytes")
    try:
        wb = openpyxl.load_workbook(io.BytesIO(raw_bytes), read_only=True, data_only=True)
    except (zipfile.BadZipFile, KeyError, ValueError, OSError) as exc:
        raise UploadFormatError(f"Corrupt or invalid XLSX workbook: {exc}") from exc

    try:
        ws = wb.active
        if ws is None:
            raise UploadFormatError("XLSX workbook contains no active worksheet")
        rows_iter = ws.iter_rows(values_only=True)
        headers = [str(h).strip() if h is not None else "" for h in next(rows_iter, ())]
        if not any(headers):
            raise UploadFormatError("XLSX header row is empty")
        dict_rows: list[dict[Any, Any]] = []
        for row in rows_iter:
            dict_rows.append(dict(zip(headers, row)))
            if len(dict_rows) > MAX_UPLOAD_ROWS:
                raise UploadFormatError(
                    f"XLSX exceeds maximum allowed row limit ({MAX_UPLOAD_ROWS} rows)"
                )
        if not dict_rows:
            raise UploadFormatError("XLSX contains no data rows")
    finally:
        wb.close()
    return parse_register_dicts(dict_rows, default_source=default_source)
