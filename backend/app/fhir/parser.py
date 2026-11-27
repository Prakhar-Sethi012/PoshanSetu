from datetime import date, datetime
from typing import Any

try:
    from fhir.resources.R4B.bundle import Bundle
except ImportError:  # pragma: no cover - fhir.resources v7 fallback
    from fhir.resources.bundle import Bundle

from app.shared.fhir_dto import MaternalBirthRecordDTO

_LOINC_HEMOGLOBIN = "718-7"
_LOINC_GESTATIONAL_AGE_EST = "11884-4"
_LOINC_GESTATIONAL_AGE_BIRTH = "76516-4"
_LOINC_LMP = "8665-2"
_LOINC_EDD = "11778-8"
_LOINC_BODY_WEIGHT = "29463-7"
_LOINC_BIRTH_WEIGHT = "8339-4"


def _parse_date(val: Any) -> date | None:
    if val is None:
        return None
    if isinstance(val, date) and not isinstance(val, datetime):
        return val
    if isinstance(val, datetime):
        return val.date()
    raw = str(val).strip()
    if not raw:
        return None
    return date.fromisoformat(raw[:10])


def _extract_codes(resource: dict[str, Any]) -> set[str]:
    codes: set[str] = set()
    code_obj = resource.get("code") or {}
    for coding in code_obj.get("coding") or []:
        c = coding.get("code")
        if c:
            codes.add(str(c))
    return codes


def _extract_patient_name(patient: dict[str, Any]) -> str | None:
    names = patient.get("name") or []
    if not names:
        return None
    first = names[0]
    if first.get("text"):
        return str(first["text"]).strip()
    parts = list(first.get("given") or [])
    if first.get("family"):
        parts.append(first["family"])
    joined = " ".join(str(p).strip() for p in parts if p).strip()
    return joined or None


def _extract_source_ref(patient: dict[str, Any], default_ref: str) -> str:
    identifiers = patient.get("identifier") or []
    for ident in identifiers:
        if ident.get("value"):
            return str(ident["value"])
    if patient.get("id"):
        return str(patient["id"])
    return default_ref


def _extract_awc_id(resource: dict[str, Any], default_awc: str = "AWC-GDC-001") -> str:
    for ident in resource.get("identifier") or []:
        system = str(ident.get("system") or "")
        if "awc" in system.lower() and ident.get("value"):
            return str(ident["value"])
    org = resource.get("managingOrganization") or {}
    if org.get("display"):
        return str(org["display"])
    for ext in resource.get("extension") or []:
        if "awc" in str(ext.get("url") or "").lower() and ext.get("valueString"):
            return str(ext["valueString"])
    return default_awc


def _weight_to_kg(vq: dict[str, Any]) -> float | None:
    if not vq or vq.get("value") is None:
        return None
    val = float(vq["value"])
    unit = str(vq.get("code") or vq.get("unit") or "kg").strip().lower()
    if unit in {"g", "gram", "grams"}:
        return round(val / 1000.0, 3)
    return round(val, 3)


def _match_subject_key(
    ref_str: str | None,
    patients: dict[str, dict[str, Any]],
) -> str:
    if ref_str and ref_str in patients:
        return ref_str
    if ref_str:
        tail = ref_str.split("/")[-1]
        for key in patients:
            if key.endswith(f"/{tail}") or key == tail:
                return key
    return ref_str or "__bundle_default__"


class FhirRchParser:
    """Strict FHIR R4/R4B parser implementing FhirRchParserProtocol for RCH / U-WIN bundles."""

    def parse_rch_bundle(self, bundle_json: dict[str, Any]) -> list[MaternalBirthRecordDTO]:
        validated = Bundle.model_validate(bundle_json)
        normalized = validated.model_dump(mode="json", by_alias=True, exclude_none=True)
        entries = normalized.get("entry") or []
        if not entries:
            return []

        patients: dict[str, dict[str, Any]] = {}
        observations: list[dict[str, Any]] = []
        med_statements: list[dict[str, Any]] = []
        default_awc = "AWC-GDC-001"
        default_facility: str | None = None

        for idx, entry in enumerate(entries):
            resource = entry.get("resource") or {}
            rtype = resource.get("resourceType")
            full_url = entry.get("fullUrl")
            if rtype == "Patient":
                pid_key = str(
                    full_url
                    or (f"Patient/{resource['id']}" if resource.get("id") else f"Patient/idx-{idx}")
                )
                patients[pid_key] = resource
                if resource.get("id"):
                    patients[str(resource["id"])] = resource
                    patients[f"Patient/{resource['id']}"] = resource
                awc = _extract_awc_id(resource, "")
                if awc:
                    default_awc = awc
            elif rtype == "Observation":
                observations.append(resource)
            elif rtype == "MedicationStatement":
                med_statements.append(resource)
            elif rtype == "Organization" and resource.get("id"):
                if str(resource["id"]).startswith("AWC"):
                    default_awc = str(resource["id"])
                elif not default_facility:
                    default_facility = str(resource.get("name") or resource["id"])

        maternal_buckets: dict[str, dict[str, Any]] = {}
        birth_buckets: dict[str, dict[str, Any]] = {}

        def _get_bucket(
            buckets: dict[str, dict[str, Any]],
            subject_key: str,
        ) -> dict[str, Any]:
            if subject_key not in buckets:
                pat = patients.get(subject_key, {})
                buckets[subject_key] = {
                    "source_ref": _extract_source_ref(pat, subject_key),
                    "awc_id": _extract_awc_id(pat, default_awc) if pat else default_awc,
                    "mother_name": _extract_patient_name(pat) if pat else None,
                }
            return buckets[subject_key]

        for obs in observations:
            codes = _extract_codes(obs)
            subj_ref = (obs.get("subject") or {}).get("reference")
            subj_key = _match_subject_key(subj_ref, patients)

            eff_date = _parse_date(obs.get("effectiveDateTime") or obs.get("valueDateTime"))
            vq = obs.get("valueQuantity") or {}
            performers = obs.get("performer") or []
            fac_id = (
                str(performers[0].get("display") or performers[0].get("reference"))
                if performers
                else default_facility
            )

            # Maternal observations
            if _LOINC_HEMOGLOBIN in codes:
                b = _get_bucket(maternal_buckets, subj_key)
                if vq.get("value") is not None:
                    b["hb_g_dl"] = float(vq["value"])
            if _LOINC_LMP in codes:
                b = _get_bucket(maternal_buckets, subj_key)
                b["lmp_date"] = _parse_date(obs.get("valueDateTime") or obs.get("valueString")) or eff_date
            if _LOINC_EDD in codes:
                b = _get_bucket(maternal_buckets, subj_key)
                b["edd_date"] = _parse_date(obs.get("valueDateTime") or obs.get("valueString")) or eff_date

            is_birth_obs = bool(codes & {_LOINC_BIRTH_WEIGHT, _LOINC_GESTATIONAL_AGE_BIRTH})
            if not is_birth_obs and _LOINC_BODY_WEIGHT in codes:
                text_l = str((obs.get("code") or {}).get("text") or "").lower()
                if "birth" in text_l:
                    is_birth_obs = True
                else:
                    b = _get_bucket(maternal_buckets, subj_key)
                    b["anc_weight_kg"] = _weight_to_kg(vq)

            if _LOINC_GESTATIONAL_AGE_EST in codes:
                text_l = str((obs.get("code") or {}).get("text") or "").lower()
                val_num = vq.get("value") if vq.get("value") is not None else obs.get("valueInteger")
                if "birth" in text_l or subj_key in birth_buckets:
                    if val_num is not None:
                        b = _get_bucket(birth_buckets, subj_key)
                        b["gestational_age_weeks"] = int(round(float(val_num)))
                else:
                    if val_num is not None:
                        b = _get_bucket(maternal_buckets, subj_key)
                        b["gestational_week"] = int(round(float(val_num)))

            if _LOINC_BIRTH_WEIGHT in codes or (is_birth_obs and _LOINC_BODY_WEIGHT in codes):
                b = _get_bucket(birth_buckets, subj_key)
                b["birth_weight_kg"] = _weight_to_kg(vq)
                if eff_date is not None:
                    b["delivery_date"] = eff_date
                if fac_id:
                    b["facility_id"] = fac_id

            if _LOINC_GESTATIONAL_AGE_BIRTH in codes:
                b = _get_bucket(birth_buckets, subj_key)
                val_num = vq.get("value") if vq.get("value") is not None else obs.get("valueInteger")
                if val_num is not None:
                    b["gestational_age_weeks"] = int(round(float(val_num)))
                if eff_date is not None and "delivery_date" not in b:
                    b["delivery_date"] = eff_date
                if fac_id and "facility_id" not in b:
                    b["facility_id"] = fac_id

            # Explicit IFA observation fallback
            obs_text = str((obs.get("code") or {}).get("text") or "").lower()
            if "ifa" in codes or "ifa" in obs_text or "iron" in obs_text:
                b = _get_bucket(maternal_buckets, subj_key)
                if obs.get("valueBoolean") is not None:
                    b["ifa_compliant"] = bool(obs["valueBoolean"])

        for med in med_statements:
            subj_ref = (med.get("subject") or {}).get("reference")
            subj_key = _match_subject_key(subj_ref, patients)
            med_text = str(
                (med.get("medicationCodeableConcept") or {}).get("text") or ""
            ).lower()
            codes = set()
            for coding in (med.get("medicationCodeableConcept") or {}).get("coding") or []:
                if coding.get("code"):
                    codes.add(str(coding["code"]).lower())
            if "ifa" in med_text or "iron" in med_text or any("ifa" in c for c in codes):
                b = _get_bucket(maternal_buckets, subj_key)
                b["ifa_compliant"] = str(med.get("status") or "").lower() in {
                    "active",
                    "completed",
                    "taken",
                }

        results: list[MaternalBirthRecordDTO] = []
        for idx, (_k, data) in enumerate(maternal_buckets.items(), start=1):
            src_ref = str(data.get("source_ref") or f"RCH-MAT-{idx}")
            results.append(
                MaternalBirthRecordDTO(
                    source_ref=src_ref,
                    record_type="MATERNAL",
                    awc_id=str(data.get("awc_id") or default_awc),
                    mother_name=data.get("mother_name"),
                    lmp_date=data.get("lmp_date"),
                    edd_date=data.get("edd_date"),
                    gestational_week=data.get("gestational_week"),
                    hb_g_dl=data.get("hb_g_dl"),
                    anc_weight_kg=data.get("anc_weight_kg"),
                    ifa_compliant=data.get("ifa_compliant"),
                )
            )

        for idx, (_k, data) in enumerate(birth_buckets.items(), start=1):
            pat = patients.get(_k, {})
            delivery_date = data.get("delivery_date") or _parse_date(pat.get("birthDate"))
            src_ref = str(data.get("source_ref") or f"RCH-BRT-{idx}")
            if _k in maternal_buckets and src_ref == maternal_buckets[_k].get("source_ref"):
                src_ref = f"{src_ref}-BIRTH"
            results.append(
                MaternalBirthRecordDTO(
                    source_ref=src_ref,
                    record_type="BIRTH",
                    awc_id=str(data.get("awc_id") or default_awc),
                    mother_name=data.get("mother_name"),
                    delivery_date=delivery_date,
                    birth_weight_kg=data.get("birth_weight_kg"),
                    gestational_age_weeks=data.get("gestational_age_weeks"),
                    facility_id=data.get("facility_id") or default_facility,
                )
            )

        return results
