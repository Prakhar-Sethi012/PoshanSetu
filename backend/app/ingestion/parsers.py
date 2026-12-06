from __future__ import annotations

import csv
from datetime import date, datetime, time, timezone
from functools import lru_cache
import io
from typing import Any, Literal
from uuid import UUID

from app.ingestion.schemas import ParsedChildRow
from app.shared.enums import MeasurementSource
from app.shared.fhir_dto import MaternalBirthRecordDTO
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
    "child_dob": "dob",
    "birth_date": "dob",
    "measurement_date": "measurement_date",
    "weighing_date": "measurement_date",
    "visit_date": "measurement_date",
    "poshan_sync_timestamp": "poshan_sync_timestamp",
    "sync_timestamp": "poshan_sync_timestamp",
    "synced_at": "poshan_sync_timestamp",
    "last_synced_at": "poshan_sync_timestamp",
    "poshan_synced_at": "poshan_sync_timestamp",
    "weight_kg": "weight_kg",
    "weight": "weight_kg",
    "wt_kg": "weight_kg",
    "child_weight_(kg)": "weight_kg",
    "child_weight_kg": "weight_kg",
    "height_cm": "height_cm",
    "height": "height_cm",
    "ht_cm": "height_cm",
    "child_height_(cm)": "height_cm",
    "child_height_cm": "height_cm",
    "length_cm": "height_cm",
    "posture": "posture",
    "muac_cm": "muac_cm",
    "muac": "muac_cm",
    "muac_(cm)": "muac_cm",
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
    "school_going": "school_going_flag",
    "school-going": "school_going_flag",
    "school_going_flag": "school_going_flag",
    "is_school_going": "school_going_flag",
    "status": "status_flag",
    "beneficiary_status": "status_flag",
    "village_lgd_code": "village_lgd_code",
    "lgd_code": "village_lgd_code",
    "sector_id": "sector_id",
    "block_id": "block_id",
    "district_id": "district_id",
    "danger_signs": "danger_signs",
    "temperature_c": "temperature_c",
    "temp_c": "temperature_c",
    "temperature": "temperature_c",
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


def _parse_optional_datetime(val: Any) -> datetime | None:
    if val is None:
        return None
    if isinstance(val, datetime):
        return val if val.tzinfo is not None else val.replace(tzinfo=timezone.utc)
    if isinstance(val, date):
        return datetime.combine(val, time.min, tzinfo=timezone.utc)
    text_val = str(val).strip()
    if not text_val or text_val.lower() in {"none", "null", "na", "n/a"}:
        return None
    try:
        dt = datetime.fromisoformat(text_val.replace("Z", "+00:00"))
        return dt if dt.tzinfo is not None else dt.replace(tzinfo=timezone.utc)
    except ValueError:
        pass
    for fmt in (
        "%Y-%m-%d %H:%M:%S",
        "%d/%m/%Y %H:%M:%S",
        "%d-%m-%Y %H:%M:%S",
        "%Y-%m-%d %H:%M",
        "%d/%m/%Y %H:%M",
        "%Y-%m-%d",
        "%d/%m/%Y",
        "%d-%m-%Y",
    ):
        try:
            parsed = datetime.strptime(text_val, fmt)
            return parsed.replace(tzinfo=timezone.utc)
        except ValueError:
            continue
    return None


def _parse_bool(val: Any, default: bool = False) -> bool:
    if val is None:
        return default
    if isinstance(val, bool):
        return val
    s = str(val).strip().lower()
    if s == "":
        return default
    return s in {"1", "true", "yes", "y", "school-going", "school_going", "school going"}


def _parse_migration_and_school(norm: dict[str, Any]) -> tuple[str, bool]:
    school_going = _parse_bool(norm.get("school_going_flag"), False)
    raw_mig = str(norm.get("migration_status") or "").strip()
    raw_status = str(norm.get("status_flag") or "").strip()

    combined_upper = f"{raw_mig} {raw_status}".upper()
    if "SCHOOL" in combined_upper:
        school_going = True

    if raw_mig:
        mig_norm = "_".join(raw_mig.upper().replace("-", " ").split())
        if mig_norm == "SCHOOL_GOING":
            migration_status = "RESIDENT"
        elif "MIGRATED" in mig_norm and "OUT" in mig_norm:
            migration_status = "MIGRATED_OUT"
        else:
            migration_status = mig_norm
    elif raw_status:
        status_norm = "_".join(raw_status.upper().replace("-", " ").split())
        if "MIGRATED" in status_norm and "OUT" in status_norm:
            migration_status = "MIGRATED_OUT"
        elif "MIGRATED" in status_norm and "IN" in status_norm:
            migration_status = "MIGRATED_IN"
        else:
            migration_status = "RESIDENT"
    else:
        migration_status = "RESIDENT"

    return migration_status, school_going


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
            if weight_kg <= 0 or weight_kg > 60.0:
                raise ValueError(f"Impossible weight_kg: {weight_kg}")

            dob = _parse_date(norm.get("dob"), "dob")
            m_date = _parse_date(norm.get("measurement_date"), "measurement_date")
            if dob > m_date:
                raise ValueError("dob cannot be after measurement_date")

            sex_val = str(norm.get("sex") or "").strip().upper()
            if sex_val not in {"M", "F"}:
                raise ValueError(f"Invalid sex: {sex_val!r}")

            height_cm = _parse_optional_float(norm.get("height_cm"))
            if height_cm is not None and (height_cm < 30.0 or height_cm > 150.0):
                raise ValueError(f"Impossible height_cm: {height_cm}")
            muac_cm = _parse_optional_float(norm.get("muac_cm"))
            if muac_cm is not None and (muac_cm < 5.0 or muac_cm > 30.0):
                raise ValueError(f"Impossible muac_cm: {muac_cm}")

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
            if oedema_raw not in {"NONE", "+", "++", "+++"}:
                raise ValueError(f"Invalid oedema_grade: {oedema_raw!r}")

            migration_status, school_going_flag = _parse_migration_and_school(norm)
            poshan_sync_ts = _parse_optional_datetime(norm.get("poshan_sync_timestamp"))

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
                    sex=sex_val,
                    dob=dob,
                    measurement_date=m_date,
                    weight_kg=weight_kg,
                    height_cm=height_cm,
                    posture=(str(norm["posture"]).strip().upper() if norm.get("posture") else None),
                    muac_cm=muac_cm,
                    oedema_grade=oedema_raw,
                    feeding_difficulty_flag=_parse_bool(norm.get("feeding_difficulty_flag"), False),
                    temperature_c=_parse_optional_float(norm.get("temperature_c")),
                    guardian_phone=(str(norm["guardian_phone"]).strip() if norm.get("guardian_phone") else None),
                    abha_raw=abha_final,
                    migration_status=migration_status,
                    school_going_flag=school_going_flag,
                    poshan_sync_timestamp=poshan_sync_ts,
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


_RCH_COLUMN_ALIASES: dict[str, str] = {
    "source_ref": "source_ref",
    "rch_id": "source_ref",
    "rch_ref_id": "source_ref",
    "uwin_id": "source_ref",
    "uwin_rch_ref_id": "source_ref",
    "mother_id": "source_ref",
    "beneficiary_id": "source_ref",
    "child_id": "source_ref",
    "record_type": "record_type",
    "type": "record_type",
    "awc_id": "awc_id",
    "awc_code": "awc_id",
    "awc": "awc_id",
    "mother_name": "mother_name",
    "name": "mother_name",
    "lmp_date": "lmp_date",
    "lmp": "lmp_date",
    "edd_date": "edd_date",
    "edd": "edd_date",
    "gestational_week": "gestational_week",
    "ga_weeks": "gestational_week",
    "hb_g_dl": "hb_g_dl",
    "hb": "hb_g_dl",
    "hemoglobin": "hb_g_dl",
    "anc_weight_kg": "anc_weight_kg",
    "weight_kg": "anc_weight_kg",
    "ifa_compliant": "ifa_compliant",
    "delivery_date": "delivery_date",
    "dob": "delivery_date",
    "birth_date": "delivery_date",
    "birth_weight_kg": "birth_weight_kg",
    "birth_wt_kg": "birth_weight_kg",
    "gestational_age_weeks": "gestational_age_weeks",
    "facility_id": "facility_id",
    "facility": "facility_id",
}


def _parse_optional_int(val: Any) -> int | None:
    if val is None:
        return None
    s = str(val).strip()
    if s == "" or s.lower() in {"none", "null", "na", "n/a"}:
        return None
    return int(float(s))


def _parse_optional_date(val: Any, field_name: str) -> date | None:
    if val is None or str(val).strip() == "" or str(val).strip().lower() in {"none", "null", "na"}:
        return None
    return _parse_date(val, field_name)


def parse_rch_csv_bytes(
    raw_bytes: bytes,
) -> tuple[list[MaternalBirthRecordDTO], list[dict[str, Any]]]:
    """Parse an RCH/U-WIN maternal & newborn CSV payload into MaternalBirthRecordDTO rows."""
    try:
        text_data = raw_bytes.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise UploadFormatError(f"RCH CSV must be valid UTF-8 text: {exc}") from exc
    if not text_data.strip():
        raise UploadFormatError("Uploaded RCH CSV file is empty")

    reader = csv.DictReader(io.StringIO(text_data))
    rows: list[dict[Any, Any]] = []
    for row in reader:
        rows.append(row)
        if len(rows) > MAX_UPLOAD_ROWS:
            raise UploadFormatError(
                f"RCH CSV exceeds maximum allowed row limit ({MAX_UPLOAD_ROWS} rows)"
            )
    if not rows:
        raise UploadFormatError("Uploaded RCH CSV contains no data rows")

    parsed: list[MaternalBirthRecordDTO] = []
    errors: list[dict[str, Any]] = []

    for idx, raw_row in enumerate(rows, start=1):
        try:
            norm: dict[str, Any] = {}
            for k, v in raw_row.items():
                if k is None:
                    continue
                canonical = _RCH_COLUMN_ALIASES.get(str(k).strip().lower().replace(" ", "_"))
                if canonical:
                    norm[canonical] = v

            source_ref = str(norm.get("source_ref") or "").strip()
            awc_id = str(norm.get("awc_id") or "").strip()
            if not source_ref or not awc_id:
                raise ValueError("Missing mandatory source_ref/rch_id or awc_id")

            delivery_dt = _parse_optional_date(norm.get("delivery_date"), "delivery_date")
            birth_wt = _parse_optional_float(norm.get("birth_weight_kg"))
            raw_type = str(norm.get("record_type") or "").strip().upper()
            if raw_type in {"BIRTH", "NEWBORN", "DELIVERY"}:
                record_type: Literal["MATERNAL", "BIRTH"] = "BIRTH"
            elif raw_type in {"MATERNAL", "ANC", "PW"}:
                record_type = "MATERNAL"
            elif birth_wt is not None or delivery_dt is not None:
                record_type = "BIRTH"
            else:
                record_type = "MATERNAL"

            parsed.append(
                MaternalBirthRecordDTO(
                    source_ref=source_ref,
                    record_type=record_type,
                    awc_id=awc_id,
                    mother_name=(str(norm["mother_name"]).strip() if norm.get("mother_name") else None),
                    lmp_date=_parse_optional_date(norm.get("lmp_date"), "lmp_date"),
                    edd_date=_parse_optional_date(norm.get("edd_date"), "edd_date"),
                    gestational_week=_parse_optional_int(norm.get("gestational_week")),
                    hb_g_dl=_parse_optional_float(norm.get("hb_g_dl")),
                    anc_weight_kg=_parse_optional_float(norm.get("anc_weight_kg")),
                    ifa_compliant=_parse_optional_bool(norm.get("ifa_compliant")),
                    delivery_date=delivery_dt,
                    birth_weight_kg=birth_wt,
                    gestational_age_weeks=_parse_optional_int(norm.get("gestational_age_weeks")),
                    facility_id=(str(norm["facility_id"]).strip() if norm.get("facility_id") else None),
                )
            )
        except Exception as exc:
            errors.append({"row_index": idx, "error": str(exc)})

    return parsed, errors
