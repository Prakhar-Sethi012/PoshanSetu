from datetime import date, datetime, timedelta, timezone
from uuid import uuid4

from httpx import ASGITransport, AsyncClient
import pytest
from sqlalchemy import delete, select, text

from app.analytics.supply_forecast import SupplyItemSnapshot, build_block_supply_forecast
from app.auth.models import AuthSession, User
from app.auth.security import hash_mpin
from app.cases.models import BlockTriageState, CaseEvent, CaseRecord
from app.identity.crypto import compute_phonetic_surname, encrypt_pii
from app.identity.models import Beneficiary, BeneficiaryPii, SplinkReviewQueue
from app.identity.splink_engine import derive_match_reasons
from app.main import app
from app.shared import clock
from app.shared.audit_stub import compute_audit_payload_hash
from app.shared.auth_stub import set_system_rls_context
from app.shared.db import AsyncSessionLocal
from app.shared.enums import CareLevel, CaseStatus, ClinicalFlag, Role


async def _seed_oversight_users(
    prefix: str, *, block_id: str, sector_id: str, phc_id: str, awc_id: str
) -> dict[str, dict[str, str]]:
    specs = [
        ("aww", Role.AWW, awc_id, None, sector_id, block_id, None),
        ("sup", Role.SUPERVISOR, None, None, sector_id, block_id, None),
        ("cdpo", Role.CDPO, None, None, None, block_id, None),
        ("phc", Role.PHC_MO, None, None, None, None, phc_id),
    ]
    created: dict[str, dict[str, str]] = {}
    async with AsyncSessionLocal() as db:
        await set_system_rls_context(db)
        for key, role, awc, village, sector, block, phc in specs:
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
                    village_lgd_code=village,
                    sector_id=sector,
                    block_id=block,
                    phc_id=phc,
                    preferred_locale="mr",
                    is_active=True,
                )
            )
            created[key] = {"user_id": uid, "login": login, "mpin": mpin}
        await db.commit()
    return created


async def _login_headers(client: AsyncClient, users: dict[str, dict[str, str]]) -> dict[str, dict[str, str]]:
    headers: dict[str, dict[str, str]] = {}
    for key, u in users.items():
        resp = await client.post(
            "/api/v1/auth/login",
            json={"phone_or_login": u["login"], "mpin": u["mpin"]},
        )
        assert resp.status_code == 200
        headers[key] = {"Authorization": f"Bearer {resp.json()['access_token']}"}
    return headers


async def _cleanup_oversight(
    *,
    user_ids: list[str],
    pseudonym_ids: list[str],
    case_ids: list[str],
    block_ids: list[str],
    review_ids: list[str],
) -> None:
    async with AsyncSessionLocal() as db:
        await set_system_rls_context(db)
        if review_ids:
            await db.execute(
                delete(SplinkReviewQueue).where(SplinkReviewQueue.review_id.in_(review_ids))
            )
        if case_ids:
            await db.execute(delete(CaseEvent).where(CaseEvent.case_id.in_(case_ids)))
            await db.execute(delete(CaseRecord).where(CaseRecord.case_id.in_(case_ids)))
        if block_ids:
            await db.execute(
                delete(BlockTriageState).where(BlockTriageState.block_id.in_(block_ids))
            )
        if pseudonym_ids:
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
async def test_cdpo_cannot_hijack_clinical_clock_and_uses_escalation_ack_and_watch_action(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("AUTH_STUB_MODE", "false")
    monkeypatch.setenv("DEMO_TIME_WARP", "false")

    prefix = f"b1clk-{uuid4().hex[:6]}"
    block_id = f"BLK-{prefix.upper()}"
    sector_id = f"SEC-{prefix.upper()}"
    phc_id = f"PHC-{prefix.upper()}"
    awc_id = "AWC-GDC-001"

    users = await _seed_oversight_users(
        prefix, block_id=block_id, sector_id=sector_id, phc_id=phc_id, awc_id=awc_id
    )
    user_ids = [u["user_id"] for u in users.values()]
    pid_l0 = f"PS-{prefix}-L0"
    pid_l2 = f"PS-{prefix}-L2"
    case_l0_id = f"CASE-{prefix}-L0"
    case_l2_id = f"CASE-{prefix}-L2"
    now = clock.get_now()
    sla_l2_initial = now + timedelta(hours=24)

    try:
        async with AsyncSessionLocal() as db:
            await set_system_rls_context(db)
            for pid in (pid_l0, pid_l2):
                db.add(
                    Beneficiary(
                        pseudonym_id=pid,
                        source_child_ref=f"REF-{pid}",
                        awc_id=awc_id,
                        village_lgd_code="538401",
                        sector_id=sector_id,
                        block_id=block_id,
                        district_id="GDC",
                        sex="F",
                        dob=date(2024, 6, 1),
                    )
                )
                await db.flush()
                db.add(
                    BeneficiaryPii(
                        pseudonym_id=pid,
                        child_name_enc=encrypt_pii("Ananya").encode("utf-8"),
                        mother_name_enc=encrypt_pii("Meera").encode("utf-8"),
                        dob_enc=encrypt_pii("2024-06-01").encode("utf-8"),
                        village_lgd_code="538401",
                        phonetic_surname=compute_phonetic_surname("Ananya"),
                        dob_year=2024,
                    )
                )

            db.add(
                CaseRecord(
                    case_id=case_l0_id,
                    pseudonym_id=pid_l0,
                    awc_id=awc_id,
                    village_lgd_code="538401",
                    sector_id=sector_id,
                    block_id=block_id,
                    phc_id=phc_id,
                    status=CaseStatus.FLAGGED.value,
                    tier1_primary_flag=ClinicalFlag.SAM_COMPLICATED.value,
                    care_level=CareLevel.EXPRESS_LANE_NRC.value,
                    is_express_lane=True,
                    owner_user_id=users["phc"]["user_id"],
                    owner_role=Role.PHC_MO.value,
                    sla_due_at=now + timedelta(hours=2),
                    escalation_level=0,
                    acknowledged_at=None,
                )
            )
            db.add(
                CaseRecord(
                    case_id=case_l2_id,
                    pseudonym_id=pid_l2,
                    awc_id=awc_id,
                    village_lgd_code="538401",
                    sector_id=sector_id,
                    block_id=block_id,
                    phc_id=phc_id,
                    status=CaseStatus.FLAGGED.value,
                    tier1_primary_flag=ClinicalFlag.SAM_COMPLICATED.value,
                    care_level=CareLevel.EXPRESS_LANE_NRC.value,
                    is_express_lane=True,
                    owner_user_id=users["cdpo"]["user_id"],
                    owner_role=Role.CDPO.value,
                    sla_due_at=sla_l2_initial,
                    escalation_level=2,
                    acknowledged_at=None,
                )
            )
            await db.commit()

        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://testserver"
        ) as client:
            hdrs = await _login_headers(client, users)

            # 1. CDPO MUST receive 403 on clinical /acknowledge
            cdpo_clinical_ack = await client.post(
                f"/api/v1/cases/{case_l2_id}/acknowledge",
                headers=hdrs["cdpo"],
                json={"notes": "CDPO attempting clinical clock stop"},
            )
            assert cdpo_clinical_ack.status_code == 403

            # AWW also cannot call clinical /acknowledge
            aww_ack = await client.post(
                f"/api/v1/cases/{case_l0_id}/acknowledge",
                headers=hdrs["aww"],
                json={},
            )
            assert aww_ack.status_code == 403

            # 2. CDPO gets 409 on /acknowledge-escalation when case is < L2 and owner != CDPO
            esc_l0_resp = await client.post(
                f"/api/v1/cases/{case_l0_id}/acknowledge-escalation",
                headers=hdrs["cdpo"],
                json={"notes": "Premature escalation ack"},
            )
            assert esc_l0_resp.status_code == 409

            # Supervisor cannot call /acknowledge-escalation -> 403
            sup_esc_resp = await client.post(
                f"/api/v1/cases/{case_l2_id}/acknowledge-escalation",
                headers=hdrs["sup"],
                json={},
            )
            assert sup_esc_resp.status_code == 403

            # 3. CDPO gets 200 on /acknowledge-escalation for L2 without mutating acknowledged_at
            esc_l2_resp = await client.post(
                f"/api/v1/cases/{case_l2_id}/acknowledge-escalation",
                headers=hdrs["cdpo"],
                json={"notes": "Escalation noted, nudging PHC"},
            )
            assert esc_l2_resp.status_code == 200
            esc_body = esc_l2_resp.json()
            assert esc_body["event_type"] == "CDPO_ESCALATION_ACK"
            assert esc_body["acknowledged_at"] is None
            assert esc_body["admin_actions"] == ["Nudge Supervisor/PHC", "Log Watch Action"]

            # 4. /watch-action validation & RBAC
            bad_watch = await client.post(
                f"/api/v1/cases/{case_l2_id}/watch-action",
                headers=hdrs["cdpo"],
                json={"action_type": "NUDGE_PHC", "notes": "   "},
            )
            assert bad_watch.status_code == 422

            aww_watch = await client.post(
                f"/api/v1/cases/{case_l0_id}/watch-action",
                headers=hdrs["aww"],
                json={"action_type": "LOG_WATCH_ACTION", "notes": "Not allowed"},
            )
            assert aww_watch.status_code == 403

            cdpo_watch = await client.post(
                f"/api/v1/cases/{case_l2_id}/watch-action",
                headers=hdrs["cdpo"],
                json={"action_type": "NUDGE_SUPERVISOR", "notes": "Follow up with PHC MO today"},
            )
            assert cdpo_watch.status_code == 200
            assert cdpo_watch.json()["action_type"] == "NUDGE_SUPERVISOR"
            assert cdpo_watch.json()["acknowledged_at"] is None

            sup_watch = await client.post(
                f"/api/v1/cases/{case_l0_id}/watch-action",
                headers=hdrs["sup"],
                json={"action_type": "NUDGE_PHC", "notes": "Confirmed transport arranged"},
            )
            assert sup_watch.status_code == 200
            assert sup_watch.json()["actor_role"] == Role.SUPERVISOR.value
            assert sup_watch.json()["acknowledged_at"] is None

            # 5. PHC_MO / SUPERVISOR CAN call clinical /acknowledge and set acknowledged_at
            phc_ack = await client.post(
                f"/api/v1/cases/{case_l0_id}/acknowledge",
                headers=hdrs["phc"],
                json={"notes": "PHC MO reviewed referral"},
            )
            assert phc_ack.status_code == 200
            assert phc_ack.json()["acknowledged_at"] is not None

            sup_backup_ack = await client.post(
                f"/api/v1/cases/{case_l2_id}/acknowledge",
                headers=hdrs["sup"],
                json={"notes": "Emergency backup clinical ack"},
            )
            assert sup_backup_ack.status_code == 200
            assert sup_backup_ack.json()["acknowledged_at"] is not None

        async with AsyncSessionLocal() as db:
            await set_system_rls_context(db)
            l2_events = (
                await db.scalars(select(CaseEvent).where(CaseEvent.case_id == case_l2_id))
            ).all()
            event_types = {(ev.metadata_json or {}).get("event_type") for ev in l2_events}
            assert "CDPO_ESCALATION_ACK" in event_types
            assert "CASE_WATCH_ACTION" in event_types

            l2_case = await db.scalar(select(CaseRecord).where(CaseRecord.case_id == case_l2_id))
            assert l2_case is not None
            assert l2_case.sla_due_at == sla_l2_initial

            audit_actions = (
                await db.execute(
                    text(
                        "SELECT action FROM clinical_core.audit_log WHERE target_id = :cid"
                    ),
                    {"cid": case_l2_id},
                )
            ).scalars().all()
            assert "CDPO_ESCALATION_ACK" in audit_actions
            assert "CASE_WATCH_NUDGE_SUPERVISOR" in audit_actions
    finally:
        await _cleanup_oversight(
            user_ids=user_ids,
            pseudonym_ids=[pid_l0, pid_l2],
            case_ids=[case_l0_id, case_l2_id],
            block_ids=[],
            review_ids=[],
        )


@pytest.mark.asyncio
async def test_quiet_mode_and_group_mode_require_governance_reason(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("AUTH_STUB_MODE", "false")
    monkeypatch.setenv("DEMO_TIME_WARP", "false")

    prefix = f"b1gov-{uuid4().hex[:6]}"
    block_id = f"BLK-{prefix.upper()}"
    sector_id = f"SEC-{prefix.upper()}"
    phc_id = f"PHC-{prefix.upper()}"
    users = await _seed_oversight_users(
        prefix, block_id=block_id, sector_id=sector_id, phc_id=phc_id, awc_id="AWC-GDC-001"
    )
    user_ids = [u["user_id"] for u in users.values()]

    try:
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://testserver"
        ) as client:
            hdrs = await _login_headers(client, users)
            cdpo_hdr = hdrs["cdpo"]

            # Quiet Mode (shadow-mode): missing or <5 non-whitespace chars -> 422
            for bad_payload in (
                {"enabled": True, "duration_days": 7},
                {"enabled": True, "duration_days": 7, "reason": "    "},
                {"enabled": True, "duration_days": 7, "reason": "abcd"},
                {"enabled": True, "duration_days": 7, "reason": "a b c d"},
            ):
                resp = await client.post(
                    "/api/v1/cdpo/shadow-mode", headers=cdpo_hdr, json=bad_payload
                )
                assert resp.status_code == 422

            shadow_reason = "District pilot calibration week"
            ok_shadow = await client.post(
                "/api/v1/cdpo/shadow-mode",
                headers=cdpo_hdr,
                json={"enabled": True, "duration_days": 7, "reason": shadow_reason},
            )
            assert ok_shadow.status_code == 200
            shadow_data = ok_shadow.json()
            assert shadow_data["reason"] == shadow_reason
            assert shadow_data["shadow_mode_until"] is not None

            # Disabling Quiet Mode without reason succeeds
            off_shadow = await client.post(
                "/api/v1/cdpo/shadow-mode",
                headers=cdpo_hdr,
                json={"enabled": False},
            )
            assert off_shadow.status_code == 200
            assert off_shadow.json()["shadow_mode_until"] is None

            # Group Mode (batch-triage): missing or <5 non-whitespace chars -> 422
            for bad_payload in (
                {"active": True, "duration_hours": 12},
                {"active": True, "duration_hours": 12, "reason": ""},
                {"active": True, "duration_hours": 12, "reason": "1234"},
                {"active": True, "duration_hours": 12, "reason": "  x y  "},
            ):
                resp = await client.post(
                    "/api/v1/cdpo/batch-triage", headers=cdpo_hdr, json=bad_payload
                )
                assert resp.status_code == 422

            batch_reason = "Flood access disruption in sector"
            ok_batch = await client.post(
                "/api/v1/cdpo/batch-triage",
                headers=cdpo_hdr,
                json={"active": True, "duration_hours": 24, "reason": batch_reason},
            )
            assert ok_batch.status_code == 200
            batch_data = ok_batch.json()
            assert batch_data["batch_triage_active"] is True
            assert batch_data["reason"] == batch_reason

            off_batch = await client.post(
                "/api/v1/cdpo/batch-triage",
                headers=cdpo_hdr,
                json={"active": False},
            )
            assert off_batch.status_code == 200
            assert off_batch.json()["batch_triage_active"] is False

        async with AsyncSessionLocal() as db:
            await set_system_rls_context(db)
            audit_rows = (
                await db.execute(
                    text(
                        "SELECT action, payload_hash FROM clinical_core.audit_log "
                        "WHERE target_id = :blk ORDER BY seq_id ASC"
                    ),
                    {"blk": block_id},
                )
            ).all()
            expected_shadow_hash = compute_audit_payload_hash(
                {
                    "enabled": True,
                    "shadow_mode_until": datetime.fromisoformat(
                        shadow_data["shadow_mode_until"]
                    ).isoformat(),
                    "reason": shadow_reason,
                }
            )
            expected_batch_hash = compute_audit_payload_hash(
                {
                    "active": True,
                    "batch_triage_expires_at": datetime.fromisoformat(
                        batch_data["batch_triage_expires_at"]
                    ).isoformat(),
                    "reason": batch_reason,
                }
            )
            assert ("CDPO_SHADOW_MODE_TOGGLED", expected_shadow_hash) in audit_rows
            assert ("CDPO_BATCH_TRIAGE_TOGGLED", expected_batch_hash) in audit_rows
    finally:
        await _cleanup_oversight(
            user_ids=user_ids,
            pseudonym_ids=[],
            case_ids=[],
            block_ids=[block_id],
            review_ids=[],
        )


@pytest.mark.asyncio
async def test_splink_queue_returns_human_readable_non_empty_match_reasons(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("AUTH_STUB_MODE", "false")
    monkeypatch.setenv("DEMO_TIME_WARP", "false")

    # Unit checks for derive_match_reasons
    reasons = derive_match_reasons(
        {
            "mother_name_similarity": 0.94,
            "phone_last4_exact": True,
            "dob_exact": False,
            "dob_diff_days": 3,
            "same_sector": True,
        },
        match_probability=0.86,
    )
    assert "Mother name 94% match" in reasons
    assert "Same phone last 4 digits" in reasons
    assert "DOB within 3 days" in reasons
    assert "Same sector" in reasons

    fallback_reasons = derive_match_reasons({}, match_probability=0.78)
    assert len(fallback_reasons) >= 1

    prefix = f"b1splk-{uuid4().hex[:6]}"
    block_id = f"BLK-{prefix.upper()}"
    sector_id = f"SEC-{prefix.upper()}"
    users = await _seed_oversight_users(
        prefix,
        block_id=block_id,
        sector_id=sector_id,
        phc_id=f"PHC-{prefix.upper()}",
        awc_id="AWC-GDC-001",
    )
    user_ids = [u["user_id"] for u in users.values()]
    pid_l = f"PS-{prefix}-L"
    pid_r = f"PS-{prefix}-R"
    review_id = f"SPLK-{prefix.upper()}"

    try:
        async with AsyncSessionLocal() as db:
            await set_system_rls_context(db)
            for pid, dob_d, child_n, mother_n in (
                (pid_l, date(2024, 3, 10), "Rohan Kale", "Sunita Kale"),
                (pid_r, date(2024, 3, 13), "Rohan Kale", "Suneeta Kale"),
            ):
                db.add(
                    Beneficiary(
                        pseudonym_id=pid,
                        source_child_ref=f"REF-{pid}",
                        awc_id="AWC-GDC-001",
                        village_lgd_code="538401",
                        sector_id=sector_id,
                        block_id=block_id,
                        district_id="GDC",
                        sex="M",
                        dob=dob_d,
                    )
                )
                await db.flush()
                db.add(
                    BeneficiaryPii(
                        pseudonym_id=pid,
                        child_name_enc=encrypt_pii(child_n).encode("utf-8"),
                        mother_name_enc=encrypt_pii(mother_n).encode("utf-8"),
                        dob_enc=encrypt_pii(dob_d.isoformat()).encode("utf-8"),
                        village_lgd_code="538401",
                        phonetic_surname=compute_phonetic_surname(child_n),
                        dob_year=dob_d.year,
                    )
                )

            db.add(
                SplinkReviewQueue(
                    review_id=review_id,
                    left_pseudonym_id=pid_l,
                    right_pseudonym_id=pid_r,
                    match_probability=0.84,
                    comparison_payload_json={
                        "block_id": block_id,
                        "same_sector": True,
                        "child_name_similarity": 1.0,
                        "mother_name_similarity": 0.92,
                        "dob_exact": False,
                        "dob_diff_days": 3,
                        "phone_last4_exact": True,
                    },
                    status="PENDING",
                )
            )
            await db.commit()

        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://testserver"
        ) as client:
            hdrs = await _login_headers(client, users)

            cdpo_q = await client.get("/api/v1/splink/queue", headers=hdrs["cdpo"])
            assert cdpo_q.status_code == 200
            cdpo_item = next(i for i in cdpo_q.json()["items"] if i["review_id"] == review_id)
            assert len(cdpo_item["match_reasons"]) >= 3
            assert "Mother name 92% match" in cdpo_item["match_reasons"]
            assert "Same phone last 4 digits" in cdpo_item["match_reasons"]
            assert "DOB within 3 days" in cdpo_item["match_reasons"]
            assert "Same sector" in cdpo_item["match_reasons"]
            # Zero PII leaked into CDPO match_reasons
            joined = " ".join(cdpo_item["match_reasons"]).lower()
            assert "rohan" not in joined and "sunita" not in joined

            sup_q = await client.get("/api/v1/splink/queue", headers=hdrs["sup"])
            assert sup_q.status_code == 200
            sup_item = next(i for i in sup_q.json()["items"] if i["review_id"] == review_id)
            assert len(sup_item["match_reasons"]) >= 3
            assert "DOB within 3 days" in sup_item["match_reasons"]
    finally:
        await _cleanup_oversight(
            user_ids=user_ids,
            pseudonym_ids=[pid_l, pid_r],
            case_ids=[],
            block_ids=[],
            review_ids=[review_id],
        )


def test_supply_forecast_single_source_of_truth_thresholds_and_labels() -> None:
    fc = build_block_supply_forecast(
        block_id="GDC-BLK-01",
        block_name="Gadchiroli",
        uncomplicated_sam_count=2,  # rutf_30d = 150
        complicated_sam_count=1,    # f75_30d = 40
        anaemic_pw_count=3,         # ifa_30d = 90
        severe_anaemic_pw_count=0,
        current_rutf_stock=20,      # == min_threshold(20) -> strictly < means NOT low stock
        current_ifa_stock=49,       # < min_threshold(50) -> low stock
        current_f75_f100_stock=18,  # > min_threshold(10) -> NOT low stock (never 18/20 false flag)
        current_ors_zinc_stock=10,  # < min_threshold(25) -> low stock
        on_order_by_item={"RUTF": 30, "IFA": 10, "F75_F100": 5, "ORS_ZINC": 0},
    )

    by_code: dict[str, SupplyItemSnapshot] = {item.item_code: item for item in fc.items}
    assert set(by_code.keys()) == {"RUTF", "IFA", "F75_F100", "ORS_ZINC"}

    assert by_code["F75_F100"].display_name == "Hospital milk packets (F-75, F-100)"
    assert by_code["F75_F100"].min_threshold == 10
    assert by_code["F75_F100"].in_stock == 18
    assert by_code["F75_F100"].is_low_stock is False
    assert by_code["F75_F100"].recommended_order_qty == max(0, 40 - 18 - 5)

    # Strictly '<': 20 < 20 is False
    assert by_code["RUTF"].min_threshold == 20
    assert by_code["RUTF"].in_stock == 20
    assert by_code["RUTF"].is_low_stock is False
    assert by_code["RUTF"].recommended_order_qty == max(0, 150 - 20 - 30)

    # 49 < 50 is True
    assert by_code["IFA"].is_low_stock is True
    assert by_code["IFA"].recommended_order_qty == max(0, 90 - 49 - 10)

    # 10 < 25 is True; target_stock = max(25, (2+1)*4=12) = 25
    assert by_code["ORS_ZINC"].is_low_stock is True
    assert by_code["ORS_ZINC"].target_stock == 25
    assert by_code["ORS_ZINC"].recommended_order_qty == max(0, 25 - 10 - 0)

    assert fc.low_stock_items_count == sum(1 for item in fc.items if item.is_low_stock)
    assert fc.low_stock_items_count == 2
