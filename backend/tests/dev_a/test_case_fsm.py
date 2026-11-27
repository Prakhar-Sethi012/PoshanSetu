from datetime import date, datetime, timedelta, timezone
from uuid import uuid4
from httpx import ASGITransport, AsyncClient
import pytest
from sqlalchemy import delete, select

from app.auth.models import AuthSession, SyncProcessedEvent, User
from app.auth.security import hash_mpin
from app.cases.models import CaseEvent, CaseRecord, MeasurementReadOnly, PostDischargeTask
from app.identity.models import Beneficiary, BeneficiaryPii
from app.main import app
from app.shared.auth_stub import set_system_rls_context
from app.shared.clock import get_now
from app.shared.db import AsyncSessionLocal
from app.shared.enums import CareLevel, CaseStatus, ClinicalFlag, QualityStatus, Role


async def _seed_fsm_fixture(prefix: str) -> dict[str, str]:
    aww_id = f"{prefix}-aww"
    phc_id = f"{prefix}-phc"
    pid = f"PS-GDC-{uuid4().hex[:6].upper()}"
    case_id = f"CASE-{prefix}-1"
    bad_meas_id = f"MEAS-{prefix}-BAD"
    good_meas_id = f"MEAS-{prefix}-GOOD"

    async with AsyncSessionLocal() as db:
        await set_system_rls_context(db)
        mpin_hash, mpin_salt = hash_mpin("1234")
        db.add_all(
            [
                User(
                    user_id=aww_id,
                    phone_or_login=aww_id,
                    mpin_hash=mpin_hash,
                    mpin_salt=mpin_salt,
                    role=Role.AWW.value,
                    awc_id="AWC-GDC-001",
                    is_active=True,
                ),
                User(
                    user_id=phc_id,
                    phone_or_login=phc_id,
                    mpin_hash=mpin_hash,
                    mpin_salt=mpin_salt,
                    role=Role.PHC_MO.value,
                    phc_id="PHC-GDC-01",
                    is_active=True,
                ),
                Beneficiary(
                    pseudonym_id=pid,
                    source_child_ref=f"{prefix}-REF",
                    awc_id="AWC-GDC-001",
                    village_lgd_code="538401",
                    sector_id="GDC-SEC-01",
                    block_id="GDC-BLK-01",
                    district_id="GDC",
                    sex="F",
                    dob=date(2025, 1, 15),
                ),
            ]
        )
        await db.flush()
        db.add_all(
            [
                MeasurementReadOnly(
                    measurement_id=bad_meas_id,
                    pseudonym_id=pid,
                    awc_id="AWC-GDC-001",
                    measurement_date=date(2026, 11, 25),
                    weight_kg=6.4,
                    height_cm=75.0,
                    oedema_grade="NONE",
                    whz=-2.6,
                    quality_status=QualityStatus.VALID.value,
                ),
                MeasurementReadOnly(
                    measurement_id=good_meas_id,
                    pseudonym_id=pid,
                    awc_id="AWC-GDC-001",
                    measurement_date=date(2026, 11, 27),
                    weight_kg=8.3,
                    height_cm=76.0,
                    oedema_grade="NONE",
                    whz=-1.45,
                    quality_status=QualityStatus.VALID.value,
                ),
            ]
        )
        await db.flush()
        db.add(
            CaseRecord(
                case_id=case_id,
                pseudonym_id=pid,
                awc_id="AWC-GDC-001",
                village_lgd_code="538401",
                sector_id="GDC-SEC-01",
                block_id="GDC-BLK-01",
                phc_id="PHC-GDC-01",
                status=CaseStatus.FLAGGED.value,
                tier1_primary_flag=ClinicalFlag.MAM.value,
                care_level=CareLevel.MAM_SUW_MONITORING.value,
                owner_user_id=aww_id,
                owner_role=Role.AWW.value,
                sla_due_at=get_now() + timedelta(days=7),
                admission_weight_kg=6.2,
            )
        )
        await db.commit()

    return {
        "aww_id": aww_id,
        "phc_id": phc_id,
        "pid": pid,
        "case_id": case_id,
        "bad_meas_id": bad_meas_id,
        "good_meas_id": good_meas_id,
    }


async def _cleanup_fsm_fixture(
    fx: dict[str, str], extra_case_ids: list[str], extra_event_ids: list
) -> None:
    async with AsyncSessionLocal() as db:
        await set_system_rls_context(db)
        all_cases = [fx["case_id"], *extra_case_ids]
        if extra_event_ids:
            await db.execute(
                delete(SyncProcessedEvent).where(
                    SyncProcessedEvent.client_event_id.in_(extra_event_ids)
                )
            )
        await db.execute(
            delete(PostDischargeTask).where(PostDischargeTask.case_id.in_(all_cases))
        )
        await db.execute(delete(CaseEvent).where(CaseEvent.case_id.in_(all_cases)))
        await db.execute(delete(CaseRecord).where(CaseRecord.case_id.in_(all_cases)))
        await db.execute(
            delete(MeasurementReadOnly).where(
                MeasurementReadOnly.pseudonym_id == fx["pid"]
            )
        )
        await db.execute(
            delete(BeneficiaryPii).where(BeneficiaryPii.pseudonym_id == fx["pid"])
        )
        await db.execute(
            delete(Beneficiary).where(Beneficiary.pseudonym_id == fx["pid"])
        )
        await db.execute(
            delete(AuthSession).where(
                AuthSession.user_id.in_([fx["aww_id"], fx["phc_id"]])
            )
        )
        await db.execute(
            delete(User).where(User.user_id.in_([fx["aww_id"], fx["phc_id"]]))
        )
        await db.commit()


@pytest.mark.asyncio
async def test_case_fsm_transitions_nrc_non_terminal_closure_proof_and_sync(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("DEMO_TIME_WARP", "false")
    prefix = f"fsm-{uuid4().hex[:6]}"
    fx = await _seed_fsm_fixture(prefix)
    extra_cases: list[str] = []
    extra_events: list = []

    try:
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://testserver"
        ) as client:
            aww_login = await client.post(
                "/api/v1/auth/login",
                json={"phone_or_login": fx["aww_id"], "mpin": "1234"},
            )
            aww_headers = {"Authorization": f"Bearer {aww_login.json()['access_token']}"}

            # 1. Illegal jump FLAGGED -> CLOSED_RECOVERED -> HTTP 409
            illegal_close = await client.post(
                f"/api/v1/cases/{fx['case_id']}/close",
                headers=aww_headers,
                json={
                    "closure_outcome": "RECOVERED_AT_AWC",
                    "closure_proof": {"measurement_id": fx["good_meas_id"]},
                },
            )
            assert illegal_close.status_code == 409

            # 2. Empty closure_proof -> HTTP 422
            empty_proof = await client.post(
                f"/api/v1/cases/{fx['case_id']}/close",
                headers=aww_headers,
                json={"closure_outcome": "RECOVERED_AT_AWC", "closure_proof": {}},
            )
            assert empty_proof.status_code == 422

            # 3. Forbidden NRC_ADMITTED ClosureOutcome -> HTTP 422
            bad_outcome = await client.post(
                f"/api/v1/cases/{fx['case_id']}/close",
                headers=aww_headers,
                json={
                    "closure_outcome": "NRC_ADMITTED",
                    "closure_proof": {"facility_id": "NRC-GDC-01"},
                },
            )
            assert bad_outcome.status_code == 422

            # 4. Valid FSM steps: FLAGGED -> CONFIRMED_CASE -> IN_NRC_CARE (non-terminal)
            t_confirm = await client.post(
                f"/api/v1/cases/{fx['case_id']}/transition",
                headers=aww_headers,
                json={
                    "to_status": "CONFIRMED_CASE",
                    "transition_key": f"{prefix}-confirm",
                },
            )
            assert t_confirm.status_code == 200
            assert t_confirm.json()["status"] == "CONFIRMED_CASE"

            # Idempotent replay of exact same transition_key
            t_confirm_replay = await client.post(
                f"/api/v1/cases/{fx['case_id']}/transition",
                headers=aww_headers,
                json={
                    "to_status": "CONFIRMED_CASE",
                    "transition_key": f"{prefix}-confirm",
                },
            )
            assert t_confirm_replay.status_code == 200
            assert t_confirm_replay.json()["idempotent_replay"] is True

            t_nrc = await client.post(
                f"/api/v1/cases/{fx['case_id']}/transition",
                headers=aww_headers,
                json={
                    "to_status": "IN_NRC_CARE",
                    "admission_weight_kg": 6.2,
                    "transition_key": f"{prefix}-nrc",
                },
            )
            assert t_nrc.status_code == 200
            assert t_nrc.json()["status"] == "IN_NRC_CARE"
            assert t_nrc.json()["closed_at"] is None

            # Create an IN_FOLLOWUP case to test Closure Proof Gate + Sync Outbox closure
            followup_case_id = f"CASE-{prefix}-FOLLOWUP"
            extra_cases.append(followup_case_id)
            async with AsyncSessionLocal() as db:
                await set_system_rls_context(db)
                db.add(
                    CaseRecord(
                        case_id=followup_case_id,
                        pseudonym_id=fx["pid"],
                        awc_id="AWC-GDC-001",
                        village_lgd_code="538401",
                        sector_id="GDC-SEC-01",
                        block_id="GDC-BLK-01",
                        phc_id="PHC-GDC-01",
                        status=CaseStatus.IN_FOLLOWUP.value,
                        tier1_primary_flag=ClinicalFlag.MAM.value,
                        care_level=CareLevel.MAM_SUW_MONITORING.value,
                        owner_user_id=fx["aww_id"],
                        owner_role=Role.AWW.value,
                        sla_due_at=get_now() + timedelta(days=7),
                        admission_weight_kg=6.2,
                    )
                )
                await db.commit()

            # 5. Unrecovered measurement (whz=-2.6 and <15% weight gain) -> HTTP 422
            unrecovered_close = await client.post(
                f"/api/v1/cases/{followup_case_id}/close",
                headers=aww_headers,
                json={
                    "closure_outcome": "RECOVERED_AT_AWC",
                    "closure_proof": {"measurement_id": fx["bad_meas_id"]},
                },
            )
            assert unrecovered_close.status_code == 422

            # 6. Valid measurement proof -> HTTP 200 CLOSED_RECOVERED
            close_key = f"{prefix}-close-ok"
            valid_close = await client.post(
                f"/api/v1/cases/{followup_case_id}/close",
                headers=aww_headers,
                json={
                    "closure_outcome": "RECOVERED_AT_AWC",
                    "closure_proof": {"measurement_id": fx["good_meas_id"]},
                    "transition_key": close_key,
                },
            )
            assert valid_close.status_code == 200
            assert valid_close.json()["status"] == "CLOSED_RECOVERED"
            assert valid_close.json()["closure_outcome"] == "RECOVERED_AT_AWC"
            assert valid_close.json()["closed_at"] is not None

            # Replay same closure transition_key -> idempotent_replay=True, zero duplicate events
            replay_close = await client.post(
                f"/api/v1/cases/{followup_case_id}/close",
                headers=aww_headers,
                json={
                    "closure_outcome": "RECOVERED_AT_AWC",
                    "closure_proof": {"measurement_id": fx["good_meas_id"]},
                    "transition_key": close_key,
                },
            )
            assert replay_close.status_code == 200
            assert replay_close.json()["idempotent_replay"] is True

            async with AsyncSessionLocal() as db:
                await set_system_rls_context(db)
                ev_rows = (
                    await db.scalars(
                        select(CaseEvent).where(
                            CaseEvent.case_id == followup_case_id,
                            CaseEvent.transition_key == close_key,
                        )
                    )
                ).all()
                assert len(ev_rows) == 1

            # 7. Sync Outbox CASE_CLOSURE_PROOF wiring (CONFLICT on bad proof, APPLIED on valid proof)
            sync_case_id = f"CASE-{prefix}-SYNC"
            extra_cases.append(sync_case_id)
            async with AsyncSessionLocal() as db:
                await set_system_rls_context(db)
                db.add(
                    CaseRecord(
                        case_id=sync_case_id,
                        pseudonym_id=fx["pid"],
                        awc_id="AWC-GDC-001",
                        village_lgd_code="538401",
                        sector_id="GDC-SEC-01",
                        block_id="GDC-BLK-01",
                        phc_id="PHC-GDC-01",
                        status=CaseStatus.IN_FOLLOWUP.value,
                        tier1_primary_flag=ClinicalFlag.MAM.value,
                        care_level=CareLevel.MAM_SUW_MONITORING.value,
                        owner_user_id=fx["aww_id"],
                        owner_role=Role.AWW.value,
                        sla_due_at=get_now() + timedelta(days=7),
                        admission_weight_kg=6.2,
                    )
                )
                await db.commit()

            ev_bad = uuid4()
            ev_good = uuid4()
            extra_events.extend([ev_bad, ev_good])
            now_iso = datetime.now(timezone.utc).isoformat()
            sync_resp = await client.post(
                "/api/v1/sync/outbox",
                headers=aww_headers,
                json={
                    "events": [
                        {
                            "client_event_id": str(ev_bad),
                            "event_type": "CASE_CLOSURE_PROOF",
                            "captured_at_device_utc": now_iso,
                            "payload": {
                                "case_id": sync_case_id,
                                "closure_outcome": "RECOVERED_AT_AWC",
                                "closure_proof": {},
                            },
                        },
                        {
                            "client_event_id": str(ev_good),
                            "event_type": "CASE_CLOSURE_PROOF",
                            "captured_at_device_utc": now_iso,
                            "payload": {
                                "case_id": sync_case_id,
                                "closure_outcome": "RECOVERED_AT_AWC",
                                "closure_proof": {"measurement_id": fx["good_meas_id"]},
                            },
                        },
                    ]
                },
            )
            assert sync_resp.status_code == 200
            statuses = [r["status"] for r in sync_resp.json()["results"]]
            assert statuses == ["CONFLICT", "APPLIED"]
    finally:
        await _cleanup_fsm_fixture(fx, extra_cases, extra_events)
