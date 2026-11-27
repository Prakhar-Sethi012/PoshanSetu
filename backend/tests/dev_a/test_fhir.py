from datetime import date, timedelta
from uuid import uuid4
from httpx import ASGITransport, AsyncClient
import pytest
from sqlalchemy import delete

try:
    from fhir.resources.R4B.bundle import Bundle
except ImportError:  # pragma: no cover
    from fhir.resources.bundle import Bundle

from app.auth.models import AuthSession, User
from app.auth.security import hash_mpin
from app.cases.models import CaseEvent, CaseRecord, MeasurementReadOnly, PostDischargeTask
from app.fhir.parser import FhirRchParser
from app.identity.crypto import compute_phonetic_surname, encrypt_pii, hmac_abha, mask_abha_display
from app.identity.models import AbhaToken, Beneficiary, BeneficiaryPii, ConsentGrant
from app.main import app
from app.shared import clock
from app.shared.auth_stub import set_system_rls_context
from app.shared.db import AsyncSessionLocal
from app.shared.enums import CareLevel, CaseStatus, ClinicalFlag, QualityStatus, Role


async def _seed_fhir_users(prefix: str) -> dict[str, dict[str, str]]:
    specs = [
        ("phc", Role.PHC_MO, None, None, None, "PHC-GDC-01", None),
        ("dpo", Role.DPO, None, None, None, None, "GDC"),
    ]
    created: dict[str, dict[str, str]] = {}
    async with AsyncSessionLocal() as db:
        await set_system_rls_context(db)
        for key, role, awc, sector, block, phc, district in specs:
            uid = f"{prefix}-u-{key}"
            login = f"{prefix}-{key}"
            mpin = "2468"
            mpin_hash, mpin_salt = hash_mpin(mpin)
            db.add(
                User(
                    user_id=uid,
                    phone_or_login=login,
                    mpin_hash=mpin_hash,
                    mpin_salt=mpin_salt,
                    role=role.value,
                    awc_id=awc,
                    sector_id=sector,
                    block_id=block,
                    phc_id=phc,
                    district_id=district,
                    preferred_locale="mr",
                    is_active=True,
                )
            )
            created[key] = {"user_id": uid, "login": login, "mpin": mpin}
        await db.commit()
    return created


async def _cleanup_fhir_data(
    *,
    user_ids: list[str],
    pseudonym_ids: list[str],
    case_ids: list[str],
    meas_ids: list[str],
) -> None:
    async with AsyncSessionLocal() as db:
        await set_system_rls_context(db)
        if case_ids:
            await db.execute(
                delete(PostDischargeTask).where(PostDischargeTask.case_id.in_(case_ids))
            )
            await db.execute(delete(CaseEvent).where(CaseEvent.case_id.in_(case_ids)))
            await db.execute(delete(CaseRecord).where(CaseRecord.case_id.in_(case_ids)))
        if meas_ids:
            await db.execute(
                delete(MeasurementReadOnly).where(
                    MeasurementReadOnly.measurement_id.in_(meas_ids)
                )
            )
        if pseudonym_ids:
            await db.execute(
                delete(AbhaToken).where(AbhaToken.pseudonym_id.in_(pseudonym_ids))
            )
            await db.execute(
                delete(ConsentGrant).where(ConsentGrant.pseudonym_id.in_(pseudonym_ids))
            )
            await db.execute(
                delete(BeneficiaryPii).where(BeneficiaryPii.pseudonym_id.in_(pseudonym_ids))
            )
            await db.execute(
                delete(Beneficiary).where(Beneficiary.pseudonym_id.in_(pseudonym_ids))
            )
        if user_ids:
            await db.execute(delete(AuthSession).where(AuthSession.user_id.in_(user_ids)))
            await db.execute(delete(User).where(User.user_id.in_(user_ids)))
        await db.commit()


@pytest.mark.asyncio
async def test_fhir_referral_discharge_bundles_and_consent_revocation_gate(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("AUTH_STUB_MODE", "false")
    monkeypatch.setenv("DEMO_TIME_WARP", "false")
    prefix = f"fhir-{uuid4().hex[:6]}"
    users = await _seed_fhir_users(prefix)
    user_ids = [u["user_id"] for u in users.values()]
    pid = f"PS-GDC-{uuid4().hex[:6].upper()}"
    consent_id = f"CNS-{prefix}"
    meas_id = f"MEAS-{prefix}-1"
    ref_case_id = f"CASE-{prefix}-REF"
    dis_case_id = f"CASE-{prefix}-DIS"
    case_ids = [ref_case_id, dis_case_id]

    try:
        now = clock.get_now()
        async with AsyncSessionLocal() as db:
            await set_system_rls_context(db)
            db.add(
                Beneficiary(
                    pseudonym_id=pid,
                    source_child_ref=f"{prefix}-R1",
                    awc_id="AWC-GDC-001",
                    village_lgd_code="538401",
                    sector_id="GDC-SEC-01",
                    block_id="GDC-BLK-01",
                    district_id="GDC",
                    sex="F",
                    dob=date(2024, 5, 10),
                )
            )
            await db.flush()
            db.add(
                BeneficiaryPii(
                    pseudonym_id=pid,
                    child_name_enc=encrypt_pii("Aarohi Patil").encode("utf-8"),
                    mother_name_enc=encrypt_pii("Meena Patil").encode("utf-8"),
                    dob_enc=encrypt_pii("2024-05-10").encode("utf-8"),
                    village_lgd_code="538401",
                    phonetic_surname=compute_phonetic_surname("Aarohi Patil"),
                    dob_year=2024,
                )
            )
            await db.flush()
            db.add(
                AbhaToken(
                    token_id=f"ABHA-{prefix}",
                    pseudonym_id=pid,
                    abha_hmac_token=hmac_abha("91-1234-5678-9012"),
                    abha_display_enc=encrypt_pii(mask_abha_display("91-1234-5678-9012")).encode("utf-8"),
                )
            )
            db.add(
                ConsentGrant(
                    consent_id=consent_id,
                    pseudonym_id=pid,
                    phc_referral_sharing=True,
                    abdm_record_sync=True,
                    sms_notifications=True,
                    channel="MOTHER_OTP",
                    notice_version="DPDP-2025-v1",
                    locale="mr",
                    status="ACTIVE",
                    granted_at=now,
                    retention_expires_at=now + timedelta(days=365),
                )
            )
            db.add(
                MeasurementReadOnly(
                    measurement_id=meas_id,
                    pseudonym_id=pid,
                    awc_id="AWC-GDC-001",
                    measurement_date=date(2026, 11, 20),
                    weight_kg=6.4,
                    height_cm=74.5,
                    muac_cm=11.0,
                    oedema_grade="++",
                    whz=-3.4,
                    waz=-3.1,
                    haz=-2.0,
                    quality_status=QualityStatus.VALID.value,
                )
            )
            db.add_all(
                [
                    CaseRecord(
                        case_id=ref_case_id,
                        pseudonym_id=pid,
                        awc_id="AWC-GDC-001",
                        village_lgd_code="538401",
                        sector_id="GDC-SEC-01",
                        block_id="GDC-BLK-01",
                        phc_id="PHC-GDC-01",
                        status=CaseStatus.REFERRED.value,
                        tier1_primary_flag=ClinicalFlag.SAM_COMPLICATED.value,
                        care_level=CareLevel.EXPRESS_LANE_NRC.value,
                        is_express_lane=True,
                        owner_user_id=users["phc"]["user_id"],
                        owner_role=Role.PHC_MO.value,
                        sla_due_at=now + timedelta(hours=2),
                    ),
                    CaseRecord(
                        case_id=dis_case_id,
                        pseudonym_id=pid,
                        awc_id="AWC-GDC-001",
                        village_lgd_code="538401",
                        sector_id="GDC-SEC-01",
                        block_id="GDC-BLK-01",
                        phc_id="PHC-GDC-01",
                        status=CaseStatus.POST_DISCHARGE_FOLLOWUP.value,
                        tier1_primary_flag=ClinicalFlag.SAM_COMPLICATED.value,
                        care_level=CareLevel.EXPRESS_LANE_NRC.value,
                        is_express_lane=True,
                        owner_user_id=users["phc"]["user_id"],
                        owner_role=Role.PHC_MO.value,
                        sla_due_at=now + timedelta(days=15),
                        admission_weight_kg=6.2,
                        discharge_weight_kg=7.1,
                        target_weight_kg=7.6,
                    ),
                ]
            )
            await db.flush()
            for day_offset in (15, 30, 45, 60):
                db.add(
                    PostDischargeTask(
                        task_id=f"pdt-{prefix}-{day_offset}",
                        case_id=dis_case_id,
                        pseudonym_id=pid,
                        awc_id="AWC-GDC-001",
                        day_offset=day_offset,
                        due_at=now + timedelta(days=day_offset),
                        status="SCHEDULED",
                    )
                )
            await db.commit()

        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://testserver"
        ) as client:
            phc_tok = (
                await client.post(
                    "/api/v1/auth/login",
                    json={"phone_or_login": users["phc"]["login"], "mpin": users["phc"]["mpin"]},
                )
            ).json()["access_token"]
            dpo_tok = (
                await client.post(
                    "/api/v1/auth/login",
                    json={"phone_or_login": users["dpo"]["login"], "mpin": users["dpo"]["mpin"]},
                )
            ).json()["access_token"]
            phc_hdr = {"Authorization": f"Bearer {phc_tok}"}
            dpo_hdr = {"Authorization": f"Bearer {dpo_tok}"}

            # DPO strictly rejected 403
            dpo_resp = await client.get(
                f"/api/v1/fhir/cases/{ref_case_id}/referral-bundle", headers=dpo_hdr
            )
            assert dpo_resp.status_code == 403

            # Referral bundle validates strictly against R4B Bundle
            ref_resp = await client.get(
                f"/api/v1/fhir/cases/{ref_case_id}/referral-bundle", headers=phc_hdr
            )
            assert ref_resp.status_code == 200
            ref_json = ref_resp.json()
            validated_ref = Bundle.model_validate(ref_json)
            assert validated_ref.type == "document"
            assert (
                "https://nrces.in/ndhm/fhir/r4/StructureDefinition/DocumentBundle"
                in ref_json["meta"]["profile"]
            )

            resources = [e["resource"] for e in ref_json["entry"]]
            loinc_codes = {
                coding["code"]
                for r in resources
                if r["resourceType"] == "Observation"
                for coding in (r.get("code") or {}).get("coding") or []
            }
            assert {"29463-7", "8302-2", "56072-2"} <= loinc_codes

            raw_dump = str(ref_json)
            assert "Aarohi Patil" not in raw_dump
            assert "Meena Patil" not in raw_dump

            # Discharge bundle validates strictly and includes 4 CarePlan activities
            dis_resp = await client.get(
                f"/api/v1/fhir/cases/{dis_case_id}/discharge-bundle", headers=phc_hdr
            )
            assert dis_resp.status_code == 200
            dis_json = dis_resp.json()
            Bundle.model_validate(dis_json)
            careplans = [
                e["resource"]
                for e in dis_json["entry"]
                if e["resource"]["resourceType"] == "CarePlan"
            ]
            assert len(careplans) == 1
            assert len(careplans[0]["activity"]) == 4

            # Revoke consent -> immediate 403 Forbidden on both FHIR exports
            revoke_resp = await client.post(
                f"/api/v1/consent/{consent_id}/revoke",
                headers=phc_hdr,
                json={"reason": "Guardian revoked consent"},
            )
            assert revoke_resp.status_code == 200

            revoked_ref = await client.get(
                f"/api/v1/fhir/cases/{ref_case_id}/referral-bundle", headers=phc_hdr
            )
            revoked_dis = await client.get(
                f"/api/v1/fhir/cases/{dis_case_id}/discharge-bundle", headers=phc_hdr
            )
            assert revoked_ref.status_code == 403
            assert revoked_dis.status_code == 403
    finally:
        await _cleanup_fhir_data(
            user_ids=user_ids,
            pseudonym_ids=[pid],
            case_ids=case_ids,
            meas_ids=[meas_id],
        )


@pytest.mark.asyncio
async def test_fhir_rch_parser_extracts_maternal_hb_and_birth_weight(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("AUTH_STUB_MODE", "false")
    monkeypatch.setenv("DEMO_TIME_WARP", "false")
    prefix = f"rch-{uuid4().hex[:6]}"
    users = await _seed_fhir_users(prefix)
    user_ids = [u["user_id"] for u in users.values()]

    rch_bundle = {
        "resourceType": "Bundle",
        "id": "rch-uwin-sample-01",
        "type": "collection",
        "entry": [
            {
                "fullUrl": "Patient/mother-1",
                "resource": {
                    "resourceType": "Patient",
                    "id": "mother-1",
                    "identifier": [
                        {"system": "https://rch.gov.in/mother", "value": "RCH-MOT-001"},
                        {"system": "https://poshansetu.gov.in/awc", "value": "AWC-GDC-001"},
                    ],
                    "name": [{"text": "Savita Gedam"}],
                    "gender": "female",
                },
            },
            {
                "fullUrl": "Patient/newborn-1",
                "resource": {
                    "resourceType": "Patient",
                    "id": "newborn-1",
                    "identifier": [
                        {"system": "https://uwin.gov.in/child", "value": "UWIN-NB-001"},
                        {"system": "https://poshansetu.gov.in/awc", "value": "AWC-GDC-001"},
                    ],
                    "gender": "female",
                    "birthDate": "2026-11-20",
                },
            },
            {
                "resource": {
                    "resourceType": "Observation",
                    "status": "final",
                    "code": {
                        "coding": [{"system": "http://loinc.org", "code": "718-7", "display": "Hemoglobin"}]
                    },
                    "subject": {"reference": "Patient/mother-1"},
                    "effectiveDateTime": "2026-11-18T10:00:00Z",
                    "valueQuantity": {"value": 6.8, "unit": "g/dL", "code": "g/dL"},
                }
            },
            {
                "resource": {
                    "resourceType": "Observation",
                    "status": "final",
                    "code": {
                        "coding": [{"system": "http://loinc.org", "code": "11884-4", "display": "Gestational age"}]
                    },
                    "subject": {"reference": "Patient/mother-1"},
                    "valueQuantity": {"value": 34, "unit": "wk", "code": "wk"},
                }
            },
            {
                "resource": {
                    "resourceType": "Observation",
                    "status": "final",
                    "code": {
                        "coding": [{"system": "http://loinc.org", "code": "8339-4", "display": "Birth weight Measured"}]
                    },
                    "subject": {"reference": "Patient/newborn-1"},
                    "effectiveDateTime": "2026-11-20T08:00:00Z",
                    "performer": [{"display": "PHC-GDC-01"}],
                    "valueQuantity": {"value": 1750, "unit": "g", "code": "g"},
                }
            },
            {
                "resource": {
                    "resourceType": "Observation",
                    "status": "final",
                    "code": {
                        "coding": [{"system": "http://loinc.org", "code": "76516-4", "display": "Gestational age at birth"}]
                    },
                    "subject": {"reference": "Patient/newborn-1"},
                    "valueQuantity": {"value": 35, "unit": "wk", "code": "wk"},
                }
            },
        ],
    }

    try:
        parsed = FhirRchParser().parse_rch_bundle(rch_bundle)
        assert len(parsed) == 2
        maternal = next(r for r in parsed if r.record_type == "MATERNAL")
        birth = next(r for r in parsed if r.record_type == "BIRTH")
        assert maternal.hb_g_dl == pytest.approx(6.8)
        assert maternal.gestational_week == 34
        assert maternal.mother_name == "Savita Gedam"
        assert maternal.awc_id == "AWC-GDC-001"
        assert birth.birth_weight_kg == pytest.approx(1.75)
        assert birth.gestational_age_weeks == 35
        assert birth.facility_id == "PHC-GDC-01"

        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://testserver"
        ) as client:
            phc_tok = (
                await client.post(
                    "/api/v1/auth/login",
                    json={"phone_or_login": users["phc"]["login"], "mpin": users["phc"]["mpin"]},
                )
            ).json()["access_token"]
            resp = await client.post(
                "/api/v1/fhir/parse-rch-bundle",
                headers={"Authorization": f"Bearer {phc_tok}"},
                json=rch_bundle,
            )
            assert resp.status_code == 200
            assert len(resp.json()) == 2
    finally:
        await _cleanup_fhir_data(
            user_ids=user_ids,
            pseudonym_ids=[],
            case_ids=[],
            meas_ids=[],
        )
