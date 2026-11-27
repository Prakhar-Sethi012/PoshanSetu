from datetime import datetime
from typing import Any
from uuid import uuid4

try:
    from fhir.resources.R4B.bundle import Bundle
except ImportError:  # pragma: no cover - fhir.resources v7 fallback
    from fhir.resources.bundle import Bundle

from app.cases.models import CaseRecord, MeasurementReadOnly, PostDischargeTask
from app.identity.crypto import decrypt_pii
from app.identity.models import AbhaToken, Beneficiary, ConsentGrant
from app.shared import clock

NRCES_DOCUMENT_BUNDLE_PROFILE = (
    "https://nrces.in/ndhm/fhir/r4/StructureDefinition/DocumentBundle"
)

_CAREPLAN_STATUS_MAP = {
    "SCHEDULED": "scheduled",
    "COMPLETED": "completed",
    "OVERDUE": "in-progress",
    "CANCELLED": "cancelled",
}


def _map_fhir_gender(sex: str) -> str:
    code = (sex or "").strip().upper()
    if code == "M":
        return "male"
    if code == "F":
        return "female"
    return "unknown"


def _build_patient_resource(
    beneficiary: Beneficiary,
    consent: ConsentGrant,
    abha_token: AbhaToken | None,
) -> dict[str, Any]:
    identifiers: list[dict[str, Any]] = [
        {
            "system": "https://poshansetu.gov.in/pseudonym",
            "value": beneficiary.pseudonym_id,
        }
    ]
    if consent.abdm_record_sync and abha_token is not None:
        masked_display: str | None = None
        if abha_token.abha_display_enc is not None:
            try:
                masked_display = decrypt_pii(abha_token.abha_display_enc)
            except Exception:
                masked_display = None
        abha_entry: dict[str, Any] = {
            "system": "https://abdm.gov.in/abha-token",
            "value": abha_token.abha_hmac_token,
        }
        if masked_display:
            abha_entry["type"] = {"text": masked_display}
        identifiers.append(abha_entry)

    return {
        "resourceType": "Patient",
        "identifier": identifiers,
        "gender": _map_fhir_gender(beneficiary.sex),
        "birthDate": beneficiary.dob.isoformat(),
    }


def _build_loinc_observation(
    *,
    patient_ref: str,
    loinc_code: str,
    display: str,
    value: float,
    unit: str,
    effective_iso: str,
    text_label: str | None = None,
    components: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    obs: dict[str, Any] = {
        "resourceType": "Observation",
        "status": "final",
        "code": {
            "coding": [
                {
                    "system": "http://loinc.org",
                    "code": loinc_code,
                    "display": display,
                }
            ],
            "text": text_label or display,
        },
        "subject": {"reference": patient_ref},
        "effectiveDateTime": effective_iso,
        "valueQuantity": {
            "value": round(float(value), 3),
            "unit": unit,
            "system": "http://unitsofmeasure.org",
            "code": unit,
        },
    }
    if components:
        obs["component"] = components
    return obs


def _build_zscore_components(measurement: MeasurementReadOnly) -> list[dict[str, Any]]:
    components: list[dict[str, Any]] = []
    z_specs = [
        ("WHZ", "Weight-for-Height Z-score", measurement.whz),
        ("WAZ", "Weight-for-Age Z-score", measurement.waz),
        ("HAZ", "Height-for-Age Z-score", measurement.haz),
        ("BAZ", "BMI-for-Age Z-score", measurement.baz),
    ]
    for code, label, val in z_specs:
        if val is None:
            continue
        components.append(
            {
                "code": {
                    "coding": [
                        {
                            "system": "https://poshansetu.gov.in/zscore",
                            "code": code,
                            "display": label,
                        }
                    ]
                },
                "valueQuantity": {
                    "value": round(float(val), 3),
                    "unit": "1",
                    "system": "http://unitsofmeasure.org",
                    "code": "1",
                },
            }
        )
    return components


def build_referral_bundle(
    *,
    case: CaseRecord,
    beneficiary: Beneficiary,
    consent: ConsentGrant,
    abha_token: AbhaToken | None = None,
    measurement: MeasurementReadOnly | None = None,
    clinical_eval_summary: dict[str, Any] | None = None,
    now: datetime | None = None,
) -> dict[str, Any]:
    """Construct and strictly validate an NRCeS ABDM R4/R4B Referral DocumentBundle."""
    ts = now or clock.get_now()
    ts_iso = ts.isoformat()

    comp_urn = f"urn:uuid:{uuid4()}"
    patient_urn = f"urn:uuid:{uuid4()}"
    sr_urn = f"urn:uuid:{uuid4()}"

    patient_resource = _build_patient_resource(beneficiary, consent, abha_token)
    obs_entries: list[dict[str, Any]] = []
    section_refs: list[dict[str, str]] = []

    if measurement is not None:
        effective_iso = f"{measurement.measurement_date.isoformat()}T00:00:00+00:00"
        z_components = _build_zscore_components(measurement)

        w_urn = f"urn:uuid:{uuid4()}"
        obs_entries.append(
            {
                "fullUrl": w_urn,
                "resource": _build_loinc_observation(
                    patient_ref=patient_urn,
                    loinc_code="29463-7",
                    display="Body Weight",
                    value=measurement.weight_kg,
                    unit="kg",
                    effective_iso=effective_iso,
                    components=z_components or None,
                ),
            }
        )
        section_refs.append({"reference": w_urn})

        if measurement.height_cm is not None:
            h_urn = f"urn:uuid:{uuid4()}"
            obs_entries.append(
                {
                    "fullUrl": h_urn,
                    "resource": _build_loinc_observation(
                        patient_ref=patient_urn,
                        loinc_code="8302-2",
                        display="Body Height",
                        value=measurement.height_cm,
                        unit="cm",
                        effective_iso=effective_iso,
                    ),
                }
            )
            section_refs.append({"reference": h_urn})

        if measurement.muac_cm is not None:
            m_urn = f"urn:uuid:{uuid4()}"
            obs_entries.append(
                {
                    "fullUrl": m_urn,
                    "resource": _build_loinc_observation(
                        patient_ref=patient_urn,
                        loinc_code="56072-2",
                        display="Mid-Upper Arm Circumference",
                        value=measurement.muac_cm,
                        unit="cm",
                        effective_iso=effective_iso,
                    ),
                }
            )
            section_refs.append({"reference": m_urn})
    else:
        eval_urn = f"urn:uuid:{uuid4()}"
        note_text = (
            f"Clinical flag {case.tier1_primary_flag}; care level {case.care_level}"
        )
        if clinical_eval_summary:
            flags = clinical_eval_summary.get("tier1_flags_json") or []
            if flags:
                note_text = f"{note_text}; flags={','.join(str(f) for f in flags)}"
        obs_entries.append(
            {
                "fullUrl": eval_urn,
                "resource": {
                    "resourceType": "Observation",
                    "status": "final",
                    "code": {
                        "coding": [
                            {
                                "system": "http://loinc.org",
                                "code": "29463-7",
                                "display": "Body Weight",
                            }
                        ],
                        "text": "Clinical Referral Assessment (pending anthropometric re-entry)",
                    },
                    "subject": {"reference": patient_urn},
                    "effectiveDateTime": ts_iso,
                    "valueString": note_text,
                },
            }
        )
        section_refs.append({"reference": eval_urn})

    section_refs.append({"reference": sr_urn})
    service_request = {
        "resourceType": "ServiceRequest",
        "status": "active",
        "intent": "order",
        "priority": "stat" if case.is_express_lane else "routine",
        "code": {
            "coding": [
                {
                    "system": "https://poshansetu.gov.in/care-level",
                    "code": case.care_level,
                    "display": case.care_level,
                }
            ]
        },
        "reasonCode": [
            {
                "coding": [
                    {
                        "system": "https://poshansetu.gov.in/clinical-flag",
                        "code": case.tier1_primary_flag,
                        "display": case.tier1_primary_flag,
                    }
                ],
                "text": f"{case.tier1_primary_flag} ({case.care_level})",
            }
        ],
        "subject": {"reference": patient_urn},
        "authoredOn": ts_iso,
        "requester": {"display": case.awc_id},
        "performer": [{"display": case.phc_id or "PHC-NRC"}],
    }

    composition = {
        "resourceType": "Composition",
        "status": "final",
        "type": {
            "coding": [
                {
                    "system": "http://snomed.info/sct",
                    "code": "422031000",
                    "display": "Referral note",
                }
            ]
        },
        "subject": {"reference": patient_urn},
        "date": ts_iso,
        "author": [{"display": case.awc_id}],
        "title": "Poshan Setu Maternal & Child Nutrition Referral",
        "section": [
            {
                "title": "Anthropometry and Referral Order",
                "entry": section_refs,
            }
        ],
    }

    bundle_dict: dict[str, Any] = {
        "resourceType": "Bundle",
        "id": f"referral-{case.case_id}",
        "meta": {"profile": [NRCES_DOCUMENT_BUNDLE_PROFILE]},
        "identifier": {
            "system": "https://poshansetu.gov.in/fhir/referral-bundle",
            "value": case.case_id,
        },
        "type": "document",
        "timestamp": ts_iso,
        "entry": [
            {"fullUrl": comp_urn, "resource": composition},
            {"fullUrl": patient_urn, "resource": patient_resource},
            *obs_entries,
            {"fullUrl": sr_urn, "resource": service_request},
        ],
    }
    validated = Bundle.model_validate(bundle_dict)
    return validated.model_dump(mode="json", by_alias=True, exclude_none=True)


def build_discharge_bundle(
    *,
    case: CaseRecord,
    beneficiary: Beneficiary,
    consent: ConsentGrant,
    abha_token: AbhaToken | None = None,
    latest_measurement: MeasurementReadOnly | None = None,
    post_discharge_tasks: list[PostDischargeTask] | None = None,
    discharge_notes: str | None = None,
    now: datetime | None = None,
) -> dict[str, Any]:
    """Construct and strictly validate an NRCeS ABDM R4/R4B Discharge DocumentBundle."""
    ts = now or clock.get_now()
    ts_iso = ts.isoformat()

    comp_urn = f"urn:uuid:{uuid4()}"
    patient_urn = f"urn:uuid:{uuid4()}"
    careplan_urn = f"urn:uuid:{uuid4()}"

    patient_resource = _build_patient_resource(beneficiary, consent, abha_token)
    obs_entries: list[dict[str, Any]] = []
    section_refs: list[dict[str, str]] = []

    weight_specs = [
        ("Admission Weight", case.admission_weight_kg),
        ("Discharge Weight", case.discharge_weight_kg),
        ("Target Recovery Weight", case.target_weight_kg),
    ]
    for label, weight_val in weight_specs:
        if weight_val is None:
            continue
        urn = f"urn:uuid:{uuid4()}"
        obs_entries.append(
            {
                "fullUrl": urn,
                "resource": _build_loinc_observation(
                    patient_ref=patient_urn,
                    loinc_code="29463-7",
                    display="Body Weight",
                    text_label=label,
                    value=weight_val,
                    unit="kg",
                    effective_iso=ts_iso,
                ),
            }
        )
        section_refs.append({"reference": urn})

    if latest_measurement is not None and latest_measurement.height_cm is not None:
        h_urn = f"urn:uuid:{uuid4()}"
        obs_entries.append(
            {
                "fullUrl": h_urn,
                "resource": _build_loinc_observation(
                    patient_ref=patient_urn,
                    loinc_code="8302-2",
                    display="Body Height",
                    value=latest_measurement.height_cm,
                    unit="cm",
                    effective_iso=f"{latest_measurement.measurement_date.isoformat()}T00:00:00+00:00",
                ),
            }
        )
        section_refs.append({"reference": h_urn})

    tasks = sorted(post_discharge_tasks or [], key=lambda t: t.day_offset)
    activities: list[dict[str, Any]] = []
    for task in tasks:
        activities.append(
            {
                "detail": {
                    "status": _CAREPLAN_STATUS_MAP.get(task.status, "scheduled"),
                    "description": (
                        f"Day {task.day_offset} post-discharge weight & clinical follow-up "
                        f"at AWC {task.awc_id} (status={task.status})"
                    ),
                    "scheduledString": f"Day {task.day_offset} due {task.due_at.isoformat()}",
                }
            }
        )

    section_refs.append({"reference": careplan_urn})
    careplan_resource: dict[str, Any] = {
        "resourceType": "CarePlan",
        "status": "active",
        "intent": "plan",
        "title": "Post-Discharge 60-Day Nutrition Follow-Up CarePlan",
        "description": discharge_notes
        or f"PHC/NRC discharge plan for case {case.case_id} ({case.tier1_primary_flag})",
        "subject": {"reference": patient_urn},
        "created": ts_iso,
    }
    if activities:
        careplan_resource["activity"] = activities

    composition = {
        "resourceType": "Composition",
        "status": "final",
        "type": {
            "coding": [
                {
                    "system": "http://snomed.info/sct",
                    "code": "373942005",
                    "display": "Discharge summary",
                }
            ]
        },
        "subject": {"reference": patient_urn},
        "date": ts_iso,
        "author": [{"display": case.phc_id or case.awc_id}],
        "title": "Poshan Setu PHC/NRC Discharge Summary & Follow-Up Plan",
        "section": [
            {
                "title": "Discharge Weights and 60-Day CarePlan",
                "entry": section_refs,
            }
        ],
    }

    bundle_dict: dict[str, Any] = {
        "resourceType": "Bundle",
        "id": f"discharge-{case.case_id}",
        "meta": {"profile": [NRCES_DOCUMENT_BUNDLE_PROFILE]},
        "identifier": {
            "system": "https://poshansetu.gov.in/fhir/discharge-bundle",
            "value": case.case_id,
        },
        "type": "document",
        "timestamp": ts_iso,
        "entry": [
            {"fullUrl": comp_urn, "resource": composition},
            {"fullUrl": patient_urn, "resource": patient_resource},
            *obs_entries,
            {"fullUrl": careplan_urn, "resource": careplan_resource},
        ],
    }
    validated = Bundle.model_validate(bundle_dict)
    return validated.model_dump(mode="json", by_alias=True, exclude_none=True)
