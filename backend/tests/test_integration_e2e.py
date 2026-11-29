import asyncio
from datetime import datetime, timezone
from uuid import uuid4

from httpx import ASGITransport, AsyncClient
import pytest
import pytest_asyncio
from sqlalchemy import delete, select, text

from app.auth.models import AuthSession, User
from app.auth.security import hash_mpin
from app.cases.models import BlockTriageState, CaseEvent, CaseRecord
from app.cases.triage_controls import reset_local_mo_caps
from app.identity.crypto import decrypt_pii
from app.identity.models import Beneficiary, BeneficiaryPii, ConsentGrant
from app.main import app
from app.shared import clock
from app.shared.auth_stub import set_system_rls_context
from app.shared.db import AsyncSessionLocal, engine
from app.shared.enums import CareLevel, CaseStatus, ClinicalFlag, Role


@pytest_asyncio.fixture(autouse=True)
async def _dispose_db_pool():
    """Dispose pooled asyncpg connections around loop-scoped tests."""
    await engine.dispose()
    yield
    await engine.dispose()


async def _cleanup_e2e(
    pseudonym_ids: list[str],
    batch_ids: list[str],
    user_ids: list[str],
    block_ids: list[str],
) -> None:
    clock.reset_time_offset()
    reset_local_mo_caps()
    async with AsyncSessionLocal() as db:
        await set_system_rls_context(db)
        if pseudonym_ids:
            case_ids = list(
                (
                    await db.scalars(
                        select(CaseRecord.case_id).where(
                            CaseRecord.pseudonym_id.in_(pseudonym_ids)
                        )
                    )
                ).all()
            )
            if case_ids:
                await db.execute(
                    text(
                        "DELETE FROM clinical_core.post_discharge_tasks WHERE case_id = ANY(:cids)"
                    ),
                    {"cids": case_ids},
                )
                await db.execute(
                    text(
                        "DELETE FROM clinical_core.shadow_alert_logs WHERE case_id = ANY(:cids)"
                    ),
                    {"cids": case_ids},
                )
                await db.execute(
                    delete(CaseEvent).where(CaseEvent.case_id.in_(case_ids))
                )
                await db.execute(
                    delete(CaseRecord).where(CaseRecord.case_id.in_(case_ids))
                )

            await db.execute(
                text(
                    "DELETE FROM clinical_core.notification_logs WHERE beneficiary_pseudonym_id = ANY(:pids)"
                ),
                {"pids": pseudonym_ids},
            )
            meas_ids = list(
                (
                    await db.execute(
                        text(
                            "SELECT measurement_id FROM clinical_core.measurements WHERE pseudonym_id = ANY(:pids)"
                        ),
                        {"pids": pseudonym_ids},
                    )
                ).scalars().all()
            )
            if meas_ids:
                await db.execute(
                    text(
                        "DELETE FROM clinical_core.clinical_evaluations WHERE measurement_id = ANY(:mids)"
                    ),
                    {"mids": meas_ids},
                )
                await db.execute(
                    text(
                        "DELETE FROM clinical_core.quality_flags WHERE measurement_id = ANY(:mids)"
                    ),
                    {"mids": meas_ids},
                )
            await db.execute(
                text(
                    "DELETE FROM clinical_core.clinical_evaluations WHERE pseudonym_id = ANY(:pids)"
                ),
                {"pids": pseudonym_ids},
            )
            await db.execute(
                text(
                    "DELETE FROM clinical_core.ml_risk_scores WHERE pseudonym_id = ANY(:pids)"
                ),
                {"pids": pseudonym_ids},
            )
            await db.execute(
                text(
                    "DELETE FROM clinical_core.measurements WHERE pseudonym_id = ANY(:pids)"
                ),
                {"pids": pseudonym_ids},
            )
            await db.execute(
                text(
                    "DELETE FROM clinical_core.birth_records WHERE child_pseudonym_id = ANY(:pids) OR mother_pseudonym_id = ANY(:pids)"
                ),
                {"pids": pseudonym_ids},
            )
            await db.execute(
                text(
                    "DELETE FROM clinical_core.maternal_profiles WHERE mother_pseudonym_id = ANY(:pids)"
                ),
                {"pids": pseudonym_ids},
            )
            await db.execute(
                delete(ConsentGrant).where(
                    ConsentGrant.pseudonym_id.in_(pseudonym_ids)
                )
            )
            await db.execute(
                text(
                    "DELETE FROM pii_vault.guardian_contacts WHERE pseudonym_id = ANY(:pids)"
                ),
                {"pids": pseudonym_ids},
            )
            await db.execute(
                delete(BeneficiaryPii).where(
                    BeneficiaryPii.pseudonym_id.in_(pseudonym_ids)
                )
            )
            await db.execute(
                delete(Beneficiary).where(
                    Beneficiary.pseudonym_id.in_(pseudonym_ids)
                )
            )

        if batch_ids:
            await db.execute(
                text(
                    "DELETE FROM clinical_core.ingestion_fingerprints WHERE batch_id = ANY(:bids)"
                ),
                {"bids": batch_ids},
            )
            await db.execute(
                text(
                    "DELETE FROM clinical_core.ingestion_batches WHERE batch_id = ANY(:bids)"
                ),
                {"bids": batch_ids},
            )

        if block_ids:
            await db.execute(
                delete(BlockTriageState).where(
                    BlockTriageState.block_id.in_(block_ids)
                )
            )

        if user_ids:
            await db.execute(
                delete(AuthSession).where(AuthSession.user_id.in_(user_ids))
            )
            await db.execute(delete(User).where(User.user_id.in_(user_ids)))

        await db.commit()


@pytest.mark.asyncio
async def test_e2e_flow_a_poshan_csv_encryption_express_lane_time_warp_and_audit(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("AUTH_STUB_MODE", "false")
    monkeypatch.setenv("ENV", "demo")
    monkeypatch.setenv("DEMO_TIME_WARP", "true")
    monkeypatch.setenv("MO_DAILY_URGENT_CAP", "10")
    clock.reset_time_offset()
    reset_local_mo_caps()

    prefix = f"e2ea-{uuid4().hex[:6]}"
    block_id = "GDC-BLK-12"
    sector_id = "GDC-SEC-24"
    awc_id = "AWC-GDC-150"
    cdpo_uid = f"{prefix}-cdpo"
    source_ref = f"POS-{prefix}"
    child_name = f"Aarav E2E {prefix}"
    mother_name = f"Sunita E2E {prefix}"
    phone = "9876501234"
    today_iso = datetime.now(timezone.utc).date().isoformat()

    created_pids: list[str] = []
    created_batches: list[str] = []

    try:
        # Seed a block CDPO user so upload auth and +2h escalation resolve cleanly.
        async with AsyncSessionLocal() as db:
            await set_system_rls_context(db)
            mpin_hash, mpin_salt = hash_mpin("4321")
            db.add(
                User(
                    user_id=cdpo_uid,
                    phone_or_login=cdpo_uid,
                    mpin_hash=mpin_hash,
                    mpin_salt=mpin_salt,
                    role=Role.CDPO.value,
                    block_id=block_id,
                    district_id="GDC",
                    is_active=True,
                )
            )
            await db.commit()

        csv_body = (
            "awc_id,village_lgd_code,sector_id,block_id,district_id,"
            "source_child_ref,child_name,mother_name,sex,dob,measurement_date,"
            "weight_kg,height_cm,posture,muac_cm,oedema_grade,danger_signs,guardian_phone\n"
            f"{awc_id},539513,{sector_id},{block_id},GDC,"
            f"{source_ref},{child_name},{mother_name},M,2025-09-15,{today_iso},"
            f"6.9,75.0,RECUMBENT,11.1,++,LETHARGY,{phone}\n"
        ).encode("utf-8")

        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://testserver"
        ) as client:
            cdpo_login = await client.post(
                "/api/v1/auth/login",
                json={"phone_or_login": cdpo_uid, "mpin": "4321"},
            )
            assert cdpo_login.status_code == 200
            cdpo_hdr = {"Authorization": f"Bearer {cdpo_login.json()['access_token']}"}

            ingest_resp = await client.post(
                "/api/v1/ingest/poshan-csv",
                headers=cdpo_hdr,
                files={"file": ("poshan_e2e.csv", csv_body, "text/csv")},
            )
            assert ingest_resp.status_code == 200, ingest_resp.text
            receipt = ingest_resp.json()
            created_batches.append(receipt["batch_id"])
            assert receipt["total_rows"] == 1
            assert receipt["new_rows"] == 1
            assert receipt["routed_clinical_valid"] == 1
            assert receipt["routed_express_lane"] == 1

            pseudonym_id = receipt["evaluations"][0]["pseudonym_id"]
            created_pids.append(pseudonym_id)

            # Verify encrypted PII in pii_vault + clinical measurement & evaluation + Express Lane case + notification log
            async with AsyncSessionLocal() as db:
                await set_system_rls_context(db)
                pii_row = await db.scalar(
                    select(BeneficiaryPii).where(
                        BeneficiaryPii.pseudonym_id == pseudonym_id
                    )
                )
                assert pii_row is not None
                assert child_name.encode("utf-8") not in pii_row.child_name_enc
                assert (
                    decrypt_pii(pii_row.child_name_enc.decode("utf-8")) == child_name
                )
                assert (
                    decrypt_pii(pii_row.mother_name_enc.decode("utf-8")) == mother_name
                )

                meas_row = (
                    await db.execute(
                        text(
                            "SELECT measurement_id, source FROM clinical_core.measurements WHERE pseudonym_id = :pid"
                        ),
                        {"pid": pseudonym_id},
                    )
                ).first()
                assert meas_row is not None
                assert meas_row[1] == "POSHAN_EXPORT"

                eval_row = (
                    await db.execute(
                        text(
                            "SELECT care_level, requires_express_lane FROM clinical_core.clinical_evaluations WHERE pseudonym_id = :pid"
                        ),
                        {"pid": pseudonym_id},
                    )
                ).first()
                assert eval_row is not None
                assert eval_row[0] == CareLevel.EXPRESS_LANE_NRC.value
                assert eval_row[1] is True

                case_row = await db.scalar(
                    select(CaseRecord).where(CaseRecord.pseudonym_id == pseudonym_id)
                )
                assert case_row is not None
                assert case_row.is_express_lane is True
                assert case_row.status == CaseStatus.REFERRED.value
                assert case_row.escalation_level == 0
                assert case_row.owner_role == Role.PHC_MO.value

                notif_rows = (
                    await db.execute(
                        text(
                            "SELECT notif_id, template_key, urgency, rendered_body FROM clinical_core.notification_logs WHERE beneficiary_pseudonym_id = :pid"
                        ),
                        {"pid": pseudonym_id},
                    )
                ).all()
                assert len(notif_rows) >= 1
                for _, _, _, body in notif_rows:
                    assert child_name not in body
                    assert mother_name not in body
                    assert phone not in body

            # Verify notification appears in demo mock SMS outbox without PII
            outbox_resp = await client.get("/api/v1/demo/mock-sms-outbox")
            assert outbox_resp.status_code == 200
            outbox_msgs = outbox_resp.json()["messages"]
            matching_msgs = [
                m for m in outbox_msgs if m.get("beneficiary_pseudonym_id") == pseudonym_id
            ]
            assert len(matching_msgs) >= 1
            for msg in matching_msgs:
                serialized = str(msg)
                assert child_name not in serialized
                assert phone not in serialized

            # Ensure wall-clock/virtual-clock ticks slightly past 2h SLA window on +2h warp
            await asyncio.sleep(0.02)
            warp_resp = await client.post(
                "/api/v1/demo/time-warp",
                json={"preset": "+2h"},
            )
            assert warp_resp.status_code == 200, warp_resp.text
            warp_data = warp_resp.json()
            escalated_ids = {
                item["case_id"] for item in warp_data["triggered_escalations"]
            }
            assert case_row.case_id in escalated_ids

            async with AsyncSessionLocal() as db:
                await set_system_rls_context(db)
                case_after = await db.scalar(
                    select(CaseRecord).where(CaseRecord.case_id == case_row.case_id)
                )
                assert case_after is not None
                assert case_after.escalation_level == 2
                assert case_after.owner_role == Role.CDPO.value

            # Switch to DPO via demo harness and verify tamper-evident audit hash chain
            dpo_resp = await client.post(
                "/api/v1/demo/switch-role",
                json={"role": Role.DPO.value},
            )
            assert dpo_resp.status_code == 200
            dpo_tok = dpo_resp.json()["access_token"]

            audit_resp = await client.get(
                "/api/v1/audit/verify",
                headers={"Authorization": f"Bearer {dpo_tok}"},
            )
            assert audit_resp.status_code == 200
            audit_data = audit_resp.json()
            assert audit_data["verified"] is True
            assert audit_data["records_checked"] >= 1
    finally:
        await _cleanup_e2e(
            created_pids,
            created_batches,
            [cdpo_uid],
            [],
        )


@pytest.mark.asyncio
async def test_e2e_flow_b_rch_fhir_bundle_persists_maternal_birth_and_express_cases(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("AUTH_STUB_MODE", "false")
    monkeypatch.setenv("ENV", "demo")
    monkeypatch.setenv("MO_DAILY_URGENT_CAP", "10")
    reset_local_mo_caps()

    prefix = f"e2eb-{uuid4().hex[:6]}"
    aww_uid = f"{prefix}-aww"
    mother_ref = f"RCH-E2E-M-{prefix}"
    newborn_ref = f"UWIN-E2E-NB-{prefix}"
    mother_name = f"Kavita E2E {prefix}"
    delivery_iso = "2026-11-26"

    rch_bundle = {
        "resourceType": "Bundle",
        "type": "collection",
        "entry": [
            {
                "fullUrl": "Patient/mother-e2e",
                "resource": {
                    "resourceType": "Patient",
                    "id": "mother-e2e",
                    "identifier": [
                        {"system": "https://rch.mohfw.gov.in/woman", "value": mother_ref},
                        {"system": "https://poshansetu.gov.in/awc", "value": "AWC-GDC-001"},
                    ],
                    "name": [{"text": mother_name}],
                    "gender": "female",
                },
            },
            {
                "fullUrl": "Patient/newborn-e2e",
                "resource": {
                    "resourceType": "Patient",
                    "id": "newborn-e2e",
                    "identifier": [
                        {"system": "https://uwin.gov.in/child", "value": newborn_ref},
                        {"system": "https://poshansetu.gov.in/awc", "value": "AWC-GDC-001"},
                    ],
                    "gender": "female",
                    "birthDate": delivery_iso,
                },
            },
            {
                "resource": {
                    "resourceType": "Observation",
                    "status": "final",
                    "code": {
                        "coding": [
                            {
                                "system": "http://loinc.org",
                                "code": "718-7",
                                "display": "Hemoglobin",
                            }
                        ]
                    },
                    "subject": {"reference": "Patient/mother-e2e"},
                    "effectiveDateTime": "2026-11-25T10:00:00Z",
                    "valueQuantity": {"value": 6.5, "unit": "g/dL", "code": "g/dL"},
                }
            },
            {
                "resource": {
                    "resourceType": "Observation",
                    "status": "final",
                    "code": {
                        "coding": [
                            {
                                "system": "http://loinc.org",
                                "code": "11884-4",
                                "display": "Gestational age",
                            }
                        ]
                    },
                    "subject": {"reference": "Patient/mother-e2e"},
                    "valueQuantity": {"value": 32, "unit": "wk", "code": "wk"},
                }
            },
            {
                "resource": {
                    "resourceType": "Observation",
                    "status": "final",
                    "code": {
                        "coding": [
                            {
                                "system": "http://loinc.org",
                                "code": "8339-4",
                                "display": "Birth weight Measured",
                            }
                        ]
                    },
                    "subject": {"reference": "Patient/newborn-e2e"},
                    "effectiveDateTime": f"{delivery_iso}T08:00:00Z",
                    "performer": [{"display": "PHC-GDC-01"}],
                    "valueQuantity": {"value": 1650, "unit": "g", "code": "g"},
                }
            },
            {
                "resource": {
                    "resourceType": "Observation",
                    "status": "final",
                    "code": {
                        "coding": [
                            {
                                "system": "http://loinc.org",
                                "code": "76516-4",
                                "display": "Gestational age at birth",
                            }
                        ]
                    },
                    "subject": {"reference": "Patient/newborn-e2e"},
                    "valueQuantity": {"value": 34, "unit": "wk", "code": "wk"},
                }
            },
        ],
    }

    created_pids: list[str] = []
    created_batches: list[str] = []

    try:
        async with AsyncSessionLocal() as db:
            await set_system_rls_context(db)
            mpin_hash, mpin_salt = hash_mpin("1234")
            db.add(
                User(
                    user_id=aww_uid,
                    phone_or_login=aww_uid,
                    mpin_hash=mpin_hash,
                    mpin_salt=mpin_salt,
                    role=Role.AWW.value,
                    awc_id="AWC-GDC-001",
                    village_lgd_code="538401",
                    sector_id="GDC-SEC-01",
                    block_id="GDC-BLK-01",
                    district_id="GDC",
                    is_active=True,
                )
            )
            await db.commit()

        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://testserver"
        ) as client:
            login_resp = await client.post(
                "/api/v1/auth/login",
                json={"phone_or_login": aww_uid, "mpin": "1234"},
            )
            assert login_resp.status_code == 200
            aww_hdr = {"Authorization": f"Bearer {login_resp.json()['access_token']}"}
            resp = await client.post(
                "/api/v1/ingest/rch-uwin",
                headers=aww_hdr,
                json=rch_bundle,
            )
            assert resp.status_code == 200, resp.text
            receipt = resp.json()
            created_batches.append(receipt["batch_id"])
            assert receipt["source_type"] == "RCH_FHIR"
            assert receipt["routed_clinical_valid"] >= 2
            assert receipt["routed_express_lane"] >= 2

            for ev in receipt["evaluations"]:
                created_pids.append(ev["pseudonym_id"])

            maternal_eval = next(
                e for e in receipt["evaluations"] if e["source_type"] == "MATERNAL"
            )
            birth_eval = next(
                e for e in receipt["evaluations"] if e["source_type"] == "BIRTH"
            )
            assert ClinicalFlag.PW_SEVERE_ANAEMIA.value in maternal_eval["tier1_flags"]
            assert maternal_eval["care_level"] == CareLevel.PW_EXPRESS_PHC.value
            assert ClinicalFlag.DAY1_FACILITY_CARE_LBW.value in birth_eval["tier1_flags"]
            assert birth_eval["care_level"] == CareLevel.SNCU_FACILITY_REFERRAL.value

            async with AsyncSessionLocal() as db:
                await set_system_rls_context(db)
                mat_row = (
                    await db.execute(
                        text(
                            "SELECT hb_g_dl, gestational_week FROM clinical_core.maternal_profiles WHERE mother_pseudonym_id = :pid"
                        ),
                        {"pid": maternal_eval["pseudonym_id"]},
                    )
                ).first()
                assert mat_row is not None
                assert mat_row[0] == pytest.approx(6.5)
                assert mat_row[1] == 32

                brt_row = (
                    await db.execute(
                        text(
                            "SELECT birth_weight_kg, gestational_age_weeks, facility_id FROM clinical_core.birth_records WHERE child_pseudonym_id = :pid"
                        ),
                        {"pid": birth_eval["pseudonym_id"]},
                    )
                ).first()
                assert brt_row is not None
                assert brt_row[0] == pytest.approx(1.65)
                assert brt_row[1] == 34
                assert brt_row[2] == "PHC-GDC-01"

                case_rows = (
                    await db.scalars(
                        select(CaseRecord).where(
                            CaseRecord.pseudonym_id.in_(created_pids)
                        )
                    )
                ).all()
                assert len(case_rows) == 2
                care_levels = {c.care_level for c in case_rows}
                assert care_levels == {
                    CareLevel.PW_EXPRESS_PHC.value,
                    CareLevel.SNCU_FACILITY_REFERRAL.value,
                }
                assert all(c.is_express_lane for c in case_rows)
                assert all(c.status == CaseStatus.REFERRED.value for c in case_rows)
    finally:
        await _cleanup_e2e(
            created_pids,
            created_batches,
            [aww_uid],
            [],
        )
