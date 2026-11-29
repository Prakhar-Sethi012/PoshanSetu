from datetime import date, timedelta
from uuid import uuid4
from httpx import ASGITransport, AsyncClient
import pytest
from sqlalchemy import delete, select, text, update

from app.auth.models import AuthSession, User
from app.auth.security import hash_mpin
from app.identity.crypto import compute_phonetic_surname, encrypt_pii
from app.identity.models import (
    Beneficiary,
    BeneficiaryPii,
    BirthRecord,
    GuardianContact,
    MaternalProfile,
    MotherChildLink,
    SplinkReviewQueue,
)
from app.main import app
from app.shared import clock
from app.shared.auth_stub import set_system_rls_context
from app.shared.db import AsyncSessionLocal
from app.shared.enums import Role


async def _seed_splink_users(prefix: str, block_id: str, sector_id: str) -> dict[str, dict[str, str]]:
    specs = [
        ("aww", Role.AWW, "AWC-GDC-001", None, sector_id, block_id, None),
        ("sup", Role.SUPERVISOR, None, None, sector_id, block_id, None),
        ("cdpo", Role.CDPO, None, None, None, block_id, None),
        ("dpo", Role.DPO, None, None, None, None, "GDC"),
    ]
    created: dict[str, dict[str, str]] = {}
    async with AsyncSessionLocal() as db:
        await set_system_rls_context(db)
        for key, role, awc, village, sector, block, district in specs:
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
                    district_id=district,
                    preferred_locale="mr",
                    is_active=True,
                )
            )
            created[key] = {"user_id": uid, "login": login, "mpin": mpin}
        await db.commit()
    return created


async def _login_tokens(
    client: AsyncClient, users: dict[str, dict[str, str]]
) -> dict[str, str]:
    tokens: dict[str, str] = {}
    for key, u in users.items():
        resp = await client.post(
            "/api/v1/auth/login",
            json={"phone_or_login": u["login"], "mpin": u["mpin"]},
        )
        assert resp.status_code == 200
        tokens[key] = resp.json()["access_token"]
    return tokens


async def _add_beneficiary(
    db,
    *,
    pid: str,
    ref: str,
    awc_id: str,
    sector_id: str,
    block_id: str,
    sex: str,
    dob: date,
    child_name: str,
    mother_name: str,
    phone: str | None = None,
    created_at=None,
) -> None:
    kwargs = {"created_at": created_at} if created_at is not None else {}
    db.add(
        Beneficiary(
            pseudonym_id=pid,
            source_child_ref=ref,
            awc_id=awc_id,
            village_lgd_code="538401",
            sector_id=sector_id,
            block_id=block_id,
            district_id="GDC",
            sex=sex,
            dob=dob,
            **kwargs,
        )
    )
    await db.flush()
    db.add(
        BeneficiaryPii(
            pseudonym_id=pid,
            child_name_enc=encrypt_pii(child_name).encode("utf-8"),
            mother_name_enc=encrypt_pii(mother_name).encode("utf-8"),
            dob_enc=encrypt_pii(dob.isoformat()).encode("utf-8"),
            village_lgd_code="538401",
            phonetic_surname=compute_phonetic_surname(child_name),
            dob_year=dob.year,
        )
    )
    if phone:
        db.add(
            GuardianContact(
                contact_id=f"cnt-{uuid4().hex[:10]}",
                pseudonym_id=pid,
                phone_enc=encrypt_pii(phone).encode("utf-8"),
                phone_last4=phone[-4:],
                preferred_locale="mr",
            )
        )


async def _cleanup_splink_data(
    *,
    user_ids: list[str],
    pseudonym_ids: list[str],
    birth_ids: list[str],
    mother_ids: list[str],
) -> None:
    async with AsyncSessionLocal() as db:
        await set_system_rls_context(db)
        if pseudonym_ids:
            await db.execute(
                delete(MotherChildLink).where(
                    MotherChildLink.child_pseudonym_id.in_(pseudonym_ids)
                )
            )
            await db.execute(
                delete(SplinkReviewQueue).where(
                    SplinkReviewQueue.left_pseudonym_id.in_(pseudonym_ids)
                    | SplinkReviewQueue.right_pseudonym_id.in_(pseudonym_ids)
                )
            )
        if birth_ids:
            await db.execute(delete(BirthRecord).where(BirthRecord.birth_id.in_(birth_ids)))
        if mother_ids:
            await db.execute(
                delete(MaternalProfile).where(
                    MaternalProfile.mother_pseudonym_id.in_(mother_ids)
                )
            )
        all_pids = list(set(pseudonym_ids) | set(mother_ids))
        if all_pids:
            await db.execute(
                update(Beneficiary)
                .where(Beneficiary.pseudonym_id.in_(all_pids))
                .values(merged_into_pseudonym_id=None)
            )
            await db.execute(
                delete(GuardianContact).where(GuardianContact.pseudonym_id.in_(all_pids))
            )
            await db.execute(
                delete(BeneficiaryPii).where(BeneficiaryPii.pseudonym_id.in_(all_pids))
            )
            await db.execute(
                delete(Beneficiary).where(Beneficiary.pseudonym_id.in_(all_pids))
            )
        if user_ids:
            await db.execute(delete(AuthSession).where(AuthSession.user_id.in_(user_ids)))
            await db.execute(delete(User).where(User.user_id.in_(user_ids)))
        await db.commit()


@pytest.mark.asyncio
async def test_splink_three_tier_auto_merge_queue_rbac_resolve_and_mother_child(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("AUTH_STUB_MODE", "false")
    monkeypatch.setenv("DEMO_TIME_WARP", "false")
    prefix = f"splk-{uuid4().hex[:6]}"
    block_id = f"BLK-{prefix.upper()}"
    sector_id = f"SEC-{prefix.upper()}"
    users = await _seed_splink_users(prefix, block_id, sector_id)
    user_ids = [u["user_id"] for u in users.values()]

    p1 = f"PS-{prefix}-01"
    p2 = f"PS-{prefix}-02"
    p_grey = f"PS-{prefix}-03"
    p_twin = f"PS-{prefix}-04"
    p_distinct = f"PS-{prefix}-05"
    p_mother = f"PS-{prefix}-M1"
    pseudonym_ids = [p1, p2, p_grey, p_twin, p_distinct]
    mother_ids = [p_mother]
    birth_ids = [f"BR-{prefix}-1"]

    try:
        now = clock.get_now()
        async with AsyncSessionLocal() as db:
            await set_system_rls_context(db)
            # P1 (canonical earliest) & P2: typo duplicate (>=0.95 -> auto-merge)
            await _add_beneficiary(
                db,
                pid=p1,
                ref=f"{prefix}-R1",
                awc_id="AWC-GDC-001",
                sector_id=sector_id,
                block_id=block_id,
                sex="M",
                dob=date(2024, 1, 15),
                child_name="Arjun Patil",
                mother_name="Sunita Patil",
                phone="+919800001234",
                created_at=now - timedelta(hours=5),
            )
            await _add_beneficiary(
                db,
                pid=p2,
                ref=f"{prefix}-R2",
                awc_id="AWC-GDC-001",
                sector_id=sector_id,
                block_id=block_id,
                sex="M",
                dob=date(2024, 1, 15),
                child_name="Arjun Patel",
                mother_name="Suneeta Patel",
                phone="+919800001234",
                created_at=now - timedelta(hours=1),
            )
            # P_grey: grey zone [0.70, 0.95) vs P1 -> review queue
            await _add_beneficiary(
                db,
                pid=p_grey,
                ref=f"{prefix}-R3",
                awc_id="AWC-GDC-002",
                sector_id=sector_id,
                block_id=block_id,
                sex="M",
                dob=date(2024, 2, 15),
                child_name="Arjun Patel",
                mother_name="Sunita Patil",
                phone="+919800009999",
                created_at=now,
            )
            # P_twin: opposite-sex twin sharing mother/DOB/phone -> <0.70 (must not merge)
            await _add_beneficiary(
                db,
                pid=p_twin,
                ref=f"{prefix}-R4",
                awc_id="AWC-GDC-001",
                sector_id=sector_id,
                block_id=block_id,
                sex="F",
                dob=date(2024, 1, 15),
                child_name="Kavya Patil",
                mother_name="Sunita Patil",
                phone="+919800001234",
                created_at=now,
            )
            # P_distinct: completely unrelated -> <0.70
            await _add_beneficiary(
                db,
                pid=p_distinct,
                ref=f"{prefix}-R5",
                awc_id="AWC-GDC-001",
                sector_id=sector_id,
                block_id=block_id,
                sex="F",
                dob=date(2023, 6, 10),
                child_name="Priya Shinde",
                mother_name="Kavita Shinde",
                phone="+919800008888",
                created_at=now,
            )
            # Mother profile + birth record for mother-child linkage
            await _add_beneficiary(
                db,
                pid=p_mother,
                ref=f"{prefix}-MR1",
                awc_id="AWC-GDC-001",
                sector_id=sector_id,
                block_id=block_id,
                sex="F",
                dob=date(1998, 4, 20),
                child_name="Sunita Patil",
                mother_name="Laxmi Patil",
                phone="+919800001234",
                created_at=now - timedelta(days=10),
            )
            db.add(
                MaternalProfile(
                    mother_pseudonym_id=p_mother,
                    awc_id="AWC-GDC-001",
                    village_lgd_code="538401",
                    rch_ref_id=f"RCH-{prefix}",
                    hb_g_dl=10.8,
                )
            )
            db.add(
                BirthRecord(
                    birth_id=birth_ids[0],
                    mother_pseudonym_id=p_mother,
                    child_pseudonym_id=p1,
                    awc_id="AWC-GDC-001",
                    delivery_date=date(2024, 1, 15),
                    birth_weight_kg=2.8,
                    uwin_rch_ref_id=f"RCH-{prefix}",
                )
            )
            await db.commit()

        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://testserver"
        ) as client:
            tokens = await _login_tokens(client, users)
            sup_hdr = {"Authorization": f"Bearer {tokens['sup']}"}
            cdpo_hdr = {"Authorization": f"Bearer {tokens['cdpo']}"}
            dpo_hdr = {"Authorization": f"Bearer {tokens['dpo']}"}
            aww_hdr = {"Authorization": f"Bearer {tokens['aww']}"}

            # DPO and AWW denied -> 403
            assert (await client.post("/api/v1/splink/run", headers=dpo_hdr, json={})).status_code == 403
            assert (await client.get("/api/v1/splink/queue", headers=dpo_hdr)).status_code == 403
            assert (await client.get("/api/v1/splink/queue", headers=aww_hdr)).status_code == 403

            # Run Splink linkage as Supervisor
            run_resp = await client.post(
                "/api/v1/splink/run",
                headers=sup_hdr,
                json={"block_id": block_id, "include_mother_child": True},
            )
            assert run_resp.status_code == 200
            run_data = run_resp.json()
            assert run_data["records_evaluated"] == 6
            assert run_data["auto_merged_count"] == 1
            assert run_data["auto_merged"][0]["canonical_pseudonym_id"] == p1
            assert run_data["auto_merged"][0]["merged_pseudonym_id"] == p2
            assert run_data["auto_merged"][0]["match_probability"] >= 0.95
            assert run_data["queued_for_review_count"] == 1
            assert run_data["mother_child_links_created"] >= 1

            review_id = run_data["queued_reviews"][0]["review_id"]
            assert 0.70 <= run_data["queued_reviews"][0]["match_probability"] < 0.95

            # Idempotent second run creates no duplicates
            run_again = await client.post(
                "/api/v1/splink/run",
                headers=sup_hdr,
                json={"block_id": block_id, "include_mother_child": True},
            )
            assert run_again.status_code == 200
            assert run_again.json()["auto_merged_count"] == 0
            assert run_again.json()["queued_for_review_count"] == 0
            assert run_again.json()["mother_child_links_created"] == 0

            # Verify DB persistence & zero PII in splink_review_queue / audit_log
            async with AsyncSessionLocal() as db:
                await set_system_rls_context(db)
                ben_p2 = await db.scalar(
                    select(Beneficiary).where(Beneficiary.pseudonym_id == p2)
                )
                ben_twin = await db.scalar(
                    select(Beneficiary).where(Beneficiary.pseudonym_id == p_twin)
                )
                assert ben_p2 is not None and ben_p2.merged_into_pseudonym_id == p1
                assert ben_twin is not None and ben_twin.merged_into_pseudonym_id is None

                q_row = await db.scalar(
                    select(SplinkReviewQueue).where(
                        SplinkReviewQueue.review_id == review_id
                    )
                )
                assert q_row is not None
                payload_str = str(q_row.comparison_payload_json).lower()
                for name_tok in ("arjun", "patil", "patel", "sunita"):
                    assert name_tok not in payload_str

                mc_rows = (
                    await db.scalars(
                        select(MotherChildLink).where(
                            MotherChildLink.mother_pseudonym_id == p_mother
                        )
                    )
                ).all()
                assert len(mc_rows) >= 1

                audit_rows = (
                    await db.execute(
                        text(
                            "SELECT action FROM clinical_core.audit_log "
                            "WHERE target_id IN (:t1, :t2)"
                        ),
                        {"t1": p2, "t2": review_id},
                    )
                ).all()
                assert {r[0] for r in audit_rows} >= {
                    "SPLINK_AUTO_MERGE",
                    "SPLINK_REVIEW_QUEUED",
                }

            # SUPERVISOR queue view includes decrypted names; CDPO queue view has ZERO PII
            sup_q = await client.get("/api/v1/splink/queue", headers=sup_hdr)
            assert sup_q.status_code == 200
            sup_item = next(i for i in sup_q.json()["items"] if i["review_id"] == review_id)
            assert sup_item["view"] == "supervisor"
            assert sup_item["left_child_name"] is not None
            assert sup_item["right_child_name"] is not None

            cdpo_q = await client.get("/api/v1/splink/queue", headers=cdpo_hdr)
            assert cdpo_q.status_code == 200
            cdpo_item = next(i for i in cdpo_q.json()["items"] if i["review_id"] == review_id)
            assert cdpo_item["view"] == "pseudonymised"
            for pii_field in (
                "left_child_name",
                "right_child_name",
                "left_mother_name",
                "right_mother_name",
                "left_dob",
                "right_dob",
            ):
                assert pii_field not in cdpo_item

            # Resolve grey-zone item -> CONFIRMED_MERGE; replay -> 409 Conflict
            resolve_resp = await client.post(
                f"/api/v1/splink/{review_id}/resolve",
                headers=sup_hdr,
                json={"decision": "CONFIRMED_MERGE", "canonical_pseudonym_id": p1},
            )
            assert resolve_resp.status_code == 200
            assert resolve_resp.json()["status"] == "CONFIRMED_MERGE"
            assert resolve_resp.json()["canonical_pseudonym_id"] == p1
            assert resolve_resp.json()["merged_duplicate_pseudonym_id"] == p_grey
            assert "merged_into_pseudonym_id" not in resolve_resp.json()

            replay_resolve = await client.post(
                f"/api/v1/splink/{review_id}/resolve",
                headers=cdpo_hdr,
                json={"decision": "KEPT_SEPARATE"},
            )
            assert replay_resolve.status_code == 409
    finally:
        await _cleanup_splink_data(
            user_ids=user_ids,
            pseudonym_ids=pseudonym_ids,
            birth_ids=birth_ids,
            mother_ids=mother_ids,
        )


@pytest.mark.asyncio
async def test_splink_resolve_keep_separate_preserves_records(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("AUTH_STUB_MODE", "false")
    monkeypatch.setenv("DEMO_TIME_WARP", "false")
    prefix = f"splksep-{uuid4().hex[:6]}"
    block_id = f"BLK-{prefix.upper()}"
    sector_id = f"SEC-{prefix.upper()}"
    users = await _seed_splink_users(prefix, block_id, sector_id)
    user_ids = [u["user_id"] for u in users.values()]
    p_a = f"PS-{prefix}-A"
    p_b = f"PS-{prefix}-B"
    pseudonym_ids = [p_a, p_b]

    try:
        async with AsyncSessionLocal() as db:
            await set_system_rls_context(db)
            await _add_beneficiary(
                db,
                pid=p_a,
                ref=f"{prefix}-A",
                awc_id="AWC-GDC-001",
                sector_id=sector_id,
                block_id=block_id,
                sex="M",
                dob=date(2024, 1, 15),
                child_name="Arjun Patil",
                mother_name="Sunita Patil",
                phone="+919800001234",
            )
            await _add_beneficiary(
                db,
                pid=p_b,
                ref=f"{prefix}-B",
                awc_id="AWC-GDC-001",
                sector_id=sector_id,
                block_id=block_id,
                sex="M",
                dob=date(2024, 2, 15),
                child_name="Arjun Patel",
                mother_name="Sunita Patil",
                phone="+919800009999",
            )
            await db.commit()

        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://testserver"
        ) as client:
            tokens = await _login_tokens(client, users)
            cdpo_hdr = {"Authorization": f"Bearer {tokens['cdpo']}"}

            run_resp = await client.post(
                "/api/v1/splink/run",
                headers=cdpo_hdr,
                json={"block_id": block_id, "include_mother_child": False},
            )
            assert run_resp.status_code == 200
            assert run_resp.json()["queued_for_review_count"] == 1
            rev_id = run_resp.json()["queued_reviews"][0]["review_id"]

            keep_resp = await client.post(
                f"/api/v1/splink/{rev_id}/resolve",
                headers=cdpo_hdr,
                json={"decision": "KEEP_SEPARATE", "notes": "Verified distinct families"},
            )
            assert keep_resp.status_code == 200
            assert keep_resp.json()["status"] == "KEPT_SEPARATE"
            assert keep_resp.json()["merged_duplicate_pseudonym_id"] is None

        async with AsyncSessionLocal() as db:
            await set_system_rls_context(db)
            ben_b = await db.scalar(
                select(Beneficiary).where(Beneficiary.pseudonym_id == p_b)
            )
            assert ben_b is not None and ben_b.merged_into_pseudonym_id is None
    finally:
        await _cleanup_splink_data(
            user_ids=user_ids,
            pseudonym_ids=pseudonym_ids,
            birth_ids=[],
            mother_ids=[],
        )
