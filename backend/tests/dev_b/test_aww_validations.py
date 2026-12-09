from __future__ import annotations

from datetime import date, timedelta
from uuid import uuid4

from httpx import ASGITransport, AsyncClient
from pydantic import ValidationError
import pytest
import pytest_asyncio
from sqlalchemy import text

from app.auth.models import User
from app.auth.security import hash_mpin
from app.clinical.maternal_newborn import MaternalAncInput
from app.core.rate_limit import reset_rate_limits
from app.identity.models import Beneficiary
from app.main import app
from app.shared import clock
from app.shared.auth_stub import set_system_rls_context
from app.shared.db import AsyncSessionLocal, engine
from app.shared.enums import Role


@pytest_asyncio.fixture(autouse=True)
async def _dispose_db_pool_per_test():
    yield
    await engine.dispose()


async def _create_aww_user(*, user_id: str, awc_id: str, village_lgd_code: str = "LGD-VAL-01") -> None:
    mpin_hash, mpin_salt = hash_mpin("1234")
    async with AsyncSessionLocal() as db:
        await set_system_rls_context(db)
        db.add(
            User(
                user_id=user_id,
                phone_or_login=user_id,
                mpin_hash=mpin_hash,
                mpin_salt=mpin_salt,
                role=Role.AWW.value,
                awc_id=awc_id,
                village_lgd_code=village_lgd_code,
                sector_id="SEC-VAL-01",
                block_id="GDC-BLK-01",
                phc_id="PHC-GDC-01",
                district_id="GDC",
                preferred_locale="en",
                is_active=True,
            )
        )
        await db.commit()


async def _login(client: AsyncClient, user_id: str) -> dict[str, str]:
    resp = await client.post("/api/v1/auth/login", json={"phone_or_login": user_id, "mpin": "1234"})
    assert resp.status_code == 200, resp.text
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


async def _cleanup(*, user_ids: list[str], pids: list[str], awc_ids: list[str]) -> None:
    async with AsyncSessionLocal() as db:
        await set_system_rls_context(db)
        if awc_ids:
            await db.execute(
                text("DELETE FROM clinical_core.awc_daily_tracks WHERE awc_id = ANY(:aids)"),
                {"aids": awc_ids},
            )
            await db.execute(
                text("DELETE FROM clinical_core.awc_daily_status WHERE awc_id = ANY(:aids)"),
                {"aids": awc_ids},
            )
        if pids:
            await db.execute(
                text(
                    "DELETE FROM clinical_core.case_events "
                    "WHERE case_id IN (SELECT case_id FROM clinical_core.cases WHERE pseudonym_id = ANY(:pids))"
                ),
                {"pids": pids},
            )
            await db.execute(
                text("DELETE FROM clinical_core.cases WHERE pseudonym_id = ANY(:pids)"),
                {"pids": pids},
            )
            await db.execute(
                text("DELETE FROM clinical_core.maternal_anc_visits WHERE mother_pseudonym_id = ANY(:pids)"),
                {"pids": pids},
            )
            await db.execute(
                text("DELETE FROM clinical_core.maternal_profiles WHERE mother_pseudonym_id = ANY(:pids)"),
                {"pids": pids},
            )
            await db.execute(
                text("DELETE FROM pii_vault.beneficiary_pii WHERE pseudonym_id = ANY(:pids)"),
                {"pids": pids},
            )
            await db.execute(
                text("DELETE FROM clinical_core.beneficiaries WHERE pseudonym_id = ANY(:pids)"),
                {"pids": pids},
            )
        if user_ids:
            await db.execute(
                text("DELETE FROM clinical_core.auth_sessions WHERE user_id = ANY(:uids)"),
                {"uids": user_ids},
            )
            await db.execute(
                text("DELETE FROM clinical_core.users WHERE user_id = ANY(:uids)"),
                {"uids": user_ids},
            )
        await db.commit()


def test_maternal_anc_schema_weight_and_lmp_bounds() -> None:
    today = clock.get_now().date()
    with pytest.raises(ValidationError):
        MaternalAncInput(
            mother_pseudonym_id="PS-MOT-LOW",
            anc_weight_kg=20.0,
            hb_g_dl=11.0,
        )

    valid = MaternalAncInput(
        source_record_id="SRC-VAL-01",
        mother_pseudonym_id="PS-MOT-OK",
        awc_id="AWC-VAL-01",
        village_lgd_code="LGD-VAL-01",
        anc_weight_kg=52.0,
        hb_g_dl=11.0,
        pregnancy_week=12,
        lmp_date=today - timedelta(weeks=12),
        visit_date=today,
    )
    assert valid.anc_weight_kg == 52.0
    assert valid.gestational_week == 12

    with pytest.raises(ValidationError):
        MaternalAncInput(
            source_record_id="SRC-VAL-02",
            mother_pseudonym_id="PS-MOT-BAD-LMP",
            awc_id="AWC-VAL-01",
            village_lgd_code="LGD-VAL-01",
            anc_weight_kg=52.0,
            pregnancy_week=12,
            lmp_date=today - timedelta(days=3),
            visit_date=today,
        )


@pytest.mark.asyncio
async def test_pregnant_weight_and_lmp_consistency_endpoints() -> None:
    await reset_rate_limits()
    uid = f"aww_val_{uuid4().hex[:8]}"
    awc_id = f"AWC-VAL-{uuid4().hex[:6]}"
    created_pids: list[str] = []
    await _create_aww_user(user_id=uid, awc_id=awc_id)
    today = clock.get_now().date()

    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            headers = await _login(client, uid)

            # Weight 20 kg -> 422
            bad_wt = await client.post(
                "/api/v1/aww/women",
                headers=headers,
                json={
                    "full_name": "Kavita Devi",
                    "husband_or_guardian_name": "Ramesh",
                    "dob": "1998-05-10",
                    "category": "PREGNANT",
                    "anc_weight_kg": 20.0,
                },
            )
            assert bad_wt.status_code == 422, bad_wt.text

            # Conflicting pregnancy_week=12 and recent lmp_date (3 days ago) -> 422
            bad_lmp = await client.post(
                "/api/v1/aww/women",
                headers=headers,
                json={
                    "full_name": "Kavita Devi",
                    "husband_or_guardian_name": "Ramesh",
                    "dob": "1998-05-10",
                    "category": "PREGNANT",
                    "anc_weight_kg": 52.0,
                    "pregnancy_week": 12,
                    "lmp_date": (today - timedelta(days=3)).isoformat(),
                },
            )
            assert bad_lmp.status_code == 422, bad_lmp.text

            # Valid weight=52 kg + consistent 12w LMP -> 200
            good_reg = await client.post(
                "/api/v1/aww/women",
                headers=headers,
                json={
                    "full_name": "Kavita Devi",
                    "husband_or_guardian_name": "Ramesh",
                    "dob": "1998-05-10",
                    "category": "PREGNANT",
                    "anc_weight_kg": 52.0,
                    "pregnancy_week": 12,
                    "lmp_date": (today - timedelta(days=84)).isoformat(),
                },
            )
            assert good_reg.status_code == 200, good_reg.text
            pid = good_reg.json()["pseudonym_id"]
            created_pids.append(pid)

            # Maternal visit: weight 20 -> 422; conflicting week 12 + 20w LMP -> 422; valid 52 -> 200
            bad_visit_wt = await client.post(
                "/api/v1/clinical/maternal-visits",
                headers=headers,
                json={
                    "mother_pseudonym_id": pid,
                    "weight_kg": 20.0,
                },
            )
            assert bad_visit_wt.status_code == 422, bad_visit_wt.text

            bad_visit_lmp = await client.post(
                "/api/v1/clinical/maternal-visits",
                headers=headers,
                json={
                    "mother_pseudonym_id": pid,
                    "weight_kg": 52.0,
                    "pregnancy_week": 12,
                    "lmp_date": (today - timedelta(days=140)).isoformat(),
                },
            )
            assert bad_visit_lmp.status_code == 422, bad_visit_lmp.text

            good_visit = await client.post(
                "/api/v1/clinical/maternal-visits",
                headers=headers,
                json={
                    "mother_pseudonym_id": pid,
                    "weight_kg": 52.0,
                    "pregnancy_week": 12,
                    "lmp_date": (today - timedelta(days=84)).isoformat(),
                    "hb_g_dl": 11.2,
                },
            )
            assert good_visit.status_code == 200, good_visit.text
    finally:
        await _cleanup(user_ids=[uid], pids=created_pids, awc_ids=[awc_id])


@pytest.mark.asyncio
async def test_move_to_lactating_delivery_date_window() -> None:
    await reset_rate_limits()
    uid = f"aww_mov_{uuid4().hex[:8]}"
    awc_id = f"AWC-MOV-{uuid4().hex[:6]}"
    created_pids: list[str] = []
    await _create_aww_user(user_id=uid, awc_id=awc_id)
    today = clock.get_now().date()

    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            headers = await _login(client, uid)
            reg = await client.post(
                "/api/v1/aww/women",
                headers=headers,
                json={
                    "full_name": "Sunita Bai",
                    "husband_or_guardian_name": "Mohan",
                    "dob": "1997-04-12",
                    "category": "PREGNANT",
                    "anc_weight_kg": 52.0,
                },
            )
            assert reg.status_code == 200, reg.text
            pid = reg.json()["pseudonym_id"]
            created_pids.append(pid)

            # Future delivery_date -> 422
            future_resp = await client.post(
                f"/api/v1/identity/beneficiaries/{pid}/move-to-lactating",
                headers=headers,
                json={"delivery_date": (today + timedelta(days=5)).isoformat()},
            )
            assert future_resp.status_code == 422, future_resp.text

            # 2 years ago -> 422
            old_resp = await client.post(
                f"/api/v1/identity/beneficiaries/{pid}/move-to-lactating",
                headers=headers,
                json={"delivery_date": (today - timedelta(days=730)).isoformat()},
            )
            assert old_resp.status_code == 422, old_resp.text

            # 2 months ago -> 200
            valid_resp = await client.post(
                f"/api/v1/identity/beneficiaries/{pid}/move-to-lactating",
                headers=headers,
                json={"delivery_date": (today - timedelta(days=60)).isoformat()},
            )
            assert valid_resp.status_code == 200, valid_resp.text
            assert valid_resp.json()["beneficiary_type"] == "LACTATING"
    finally:
        await _cleanup(user_ids=[uid], pids=created_pids, awc_ids=[awc_id])


@pytest.mark.asyncio
async def test_daily_track_yes_is_locked_one_way() -> None:
    await reset_rate_limits()
    uid = f"aww_trk_{uuid4().hex[:8]}"
    awc_id = f"AWC-TRK-{uuid4().hex[:6]}"
    child_pid = f"PS-GDC-TRK-{uuid4().hex[:8]}"
    await _create_aww_user(user_id=uid, awc_id=awc_id)

    async with AsyncSessionLocal() as db:
        await set_system_rls_context(db)
        db.add(
            Beneficiary(
                pseudonym_id=child_pid,
                source_child_ref=f"SRC-{child_pid}",
                beneficiary_type="CHILD",
                dob=clock.get_now().date() - timedelta(days=1400),
                sex="F",
                awc_id=awc_id,
                village_lgd_code="LGD-VAL-01",
                sector_id="SEC-VAL-01",
                block_id="GDC-BLK-01",
                district_id="GDC",
                migration_status="RESIDENT",
            )
        )
        await db.commit()

    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            headers = await _login(client, uid)

            centre = await client.post(
                "/api/v1/aww/centre-status",
                headers=headers,
                json={
                    "is_open": True,
                    "photo_media_id": "photo-open-test",
                },
            )
            assert centre.status_code == 200, centre.text

            first = await client.post(
                "/api/v1/aww/daily-track",
                headers=headers,
                json={
                    "items": [
                        {
                            "pseudonym_id": child_pid,
                            "verified_by": "PARENT",
                            "attendance": True,
                            "morning_snack": True,
                            "hot_cooked_meal": False,
                        }
                    ]
                },
            )
            assert first.status_code == 200, first.text
            row1 = next(r for r in first.json()["children"] if r["pseudonym_id"] == child_pid)
            assert row1["morning_snack"] is True
            assert row1["hot_cooked_meal"] is False

            # Attempt to revert attendance & morning_snack to False while marking hot_cooked_meal=True
            second = await client.post(
                "/api/v1/aww/daily-track",
                headers=headers,
                json={
                    "items": [
                        {
                            "pseudonym_id": child_pid,
                            "verified_by": "PARENT",
                            "attendance": False,
                            "morning_snack": False,
                            "hot_cooked_meal": True,
                        }
                    ]
                },
            )
            assert second.status_code == 200, second.text
            row2 = next(r for r in second.json()["children"] if r["pseudonym_id"] == child_pid)
            assert row2["attendance"] is True
            assert row2["morning_snack"] is True
            assert row2["hot_cooked_meal"] is True
    finally:
        await _cleanup(user_ids=[uid], pids=[child_pid], awc_ids=[awc_id])


def test_maternal_anc_weight_gap_plausibility() -> None:
    today = clock.get_now().date()
    with pytest.raises(ValidationError, match="20 kg"):
        MaternalAncInput(
            source_record_id="SRC-GAP-01",
            mother_pseudonym_id="PS-GDC-TEST",
            awc_id="AWC-VAL-01",
            village_lgd_code="LGD-VAL-01",
            visit_date=today,
            anc_weight_kg=80.0,
            prior_anc_weight_kg=55.0,
            hb_g_dl=11.0,
            lmp_date=today - timedelta(days=140),
            pregnancy_week=20,
        )

    valid = MaternalAncInput(
        source_record_id="SRC-GAP-02",
        mother_pseudonym_id="PS-GDC-TEST",
        awc_id="AWC-VAL-01",
        village_lgd_code="LGD-VAL-01",
        visit_date=today,
        anc_weight_kg=58.0,
        prior_anc_weight_kg=55.0,
        hb_g_dl=11.0,
        lmp_date=today - timedelta(days=140),
        pregnancy_week=20,
    )
    assert valid.anc_weight_kg == 58.0

