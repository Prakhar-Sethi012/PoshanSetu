from datetime import date
from uuid import uuid4
from httpx import ASGITransport, AsyncClient
import pytest
from sqlalchemy import delete, text

from app.auth.models import AuthSession, User
from app.auth.security import hash_mpin
from app.governance.suppression import (
    suppress_1d_counts,
    suppress_dict_counts,
    suppress_table_rows,
)
from app.identity.crypto import compute_phonetic_surname, encrypt_pii
from app.identity.models import Beneficiary, BeneficiaryPii
from app.main import app
from app.shared.auth_stub import set_system_rls_context
from app.shared.db import AsyncSessionLocal
from app.shared.enums import Role


def test_small_cell_1d_and_2d_suppression_prevents_back_calculation() -> None:
    assert suppress_1d_counts([0, 3, 7, 15]) == [0, "<5", "<5", 15]
    assert suppress_1d_counts([17, 3]) == ["<5", "<5"]
    assert suppress_1d_counts([0, 2, 4, 15]) == [0, "<5", "<5", 15]
    assert suppress_1d_counts([0, 10, 20]) == [0, 10, 20]

    assert suppress_dict_counts({"a": 0, "b": 3, "c": 7, "d": 15}) == {
        "a": 0,
        "b": "<5",
        "c": "<5",
        "d": 15,
    }

    matrix = [
        {"village": "V1", "sam": 2, "mam": 10, "other": 15},
        {"village": "V2", "sam": 8, "mam": 12, "other": 20},
        {"village": "V3", "sam": 9, "mam": 14, "other": 25},
    ]
    suppressed = suppress_table_rows(matrix, ["sam", "mam", "other"])
    assert suppressed[0]["sam"] == "<5"
    assert suppressed[0]["mam"] == "<5"
    assert suppressed[0]["other"] == 15
    assert suppressed[1]["sam"] == "<5"
    assert suppressed[1]["mam"] == "<5"
    assert suppressed[1]["other"] == 20
    assert suppressed[2]["sam"] == 9
    assert suppressed[2]["mam"] == 14
    assert suppressed[2]["other"] == 25


@pytest.mark.asyncio
async def test_ndgfp_export_json_csv_suppression_and_zero_pii(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("AUTH_STUB_MODE", "false")
    monkeypatch.setenv("DEMO_TIME_WARP", "false")
    prefix = f"ndgfp-{uuid4().hex[:6]}"
    block_id = f"BLK-{prefix.upper()}"
    district_id = f"DIST-{prefix.upper()}"
    sector_id = f"SEC-{prefix.upper()}"
    v_small = f"{prefix}-V1"
    v_medium = f"{prefix}-V2"
    v_large = f"{prefix}-V3"
    score_id = f"SCR-{prefix}"

    specs = [
        ("aww", Role.AWW, "AWC-GDC-001", None, None),
        ("cdpo", Role.CDPO, None, block_id, None),
        ("dpo", Role.DPO, None, None, district_id),
    ]
    users: dict[str, dict[str, str]] = {}
    pseudonym_ids: list[str] = []

    try:
        async with AsyncSessionLocal() as db:
            await set_system_rls_context(db)
            for key, role, awc, blk, dist in specs:
                uid = f"{prefix}-{key}"
                mpin_hash, mpin_salt = hash_mpin("2468")
                db.add(
                    User(
                        user_id=uid,
                        phone_or_login=uid,
                        mpin_hash=mpin_hash,
                        mpin_salt=mpin_salt,
                        role=role.value,
                        awc_id=awc,
                        block_id=blk,
                        district_id=dist,
                        preferred_locale="mr",
                        is_active=True,
                    )
                )
                users[key] = {"user_id": uid, "login": uid}
            await db.flush()

            # 3 children in v_small (primary-suppressed), 7 in v_medium (secondary-suppressed), 15 in v_large
            village_counts = [(v_small, 3), (v_medium, 7), (v_large, 15)]
            for village_code, count in village_counts:
                for i in range(count):
                    pid = f"PS-{prefix}-{village_code[-2:]}-{i:02d}"
                    pseudonym_ids.append(pid)
                    db.add(
                        Beneficiary(
                            pseudonym_id=pid,
                            source_child_ref=f"{pid}-REF",
                            awc_id="AWC-GDC-001",
                            village_lgd_code=village_code,
                            sector_id=sector_id,
                            block_id=block_id,
                            district_id=district_id,
                            sex="F",
                            dob=date(2024, 5, 1),
                        )
                    )
                    await db.flush()
                    db.add(
                        BeneficiaryPii(
                            pseudonym_id=pid,
                            child_name_enc=encrypt_pii("SecretNdgfpChild").encode("utf-8"),
                            mother_name_enc=encrypt_pii("SecretNdgfpMother").encode("utf-8"),
                            dob_enc=encrypt_pii("2024-05-01").encode("utf-8"),
                            village_lgd_code=village_code,
                            phonetic_surname=compute_phonetic_surname("SecretNdgfpChild"),
                            dob_year=2024,
                        )
                    )

            await db.execute(
                text(
                    """
                    INSERT INTO clinical_core.awc_quality_scores
                    (score_id, awc_id, sector_id, computed_date, quality_score, digit_heaping_pct)
                    VALUES (:sid, 'AWC-GDC-001', :sec, :cdate, 88.5, 4.2)
                    """
                ),
                {"sid": score_id, "sec": sector_id, "cdate": date(2026, 11, 27)},
            )
            await db.commit()

        user_ids = [u["user_id"] for u in users.values()]
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://testserver"
        ) as client:
            aww_tok = (
                await client.post(
                    "/api/v1/auth/login",
                    json={"phone_or_login": users["aww"]["login"], "mpin": "2468"},
                )
            ).json()["access_token"]
            cdpo_tok = (
                await client.post(
                    "/api/v1/auth/login",
                    json={"phone_or_login": users["cdpo"]["login"], "mpin": "2468"},
                )
            ).json()["access_token"]
            dpo_tok = (
                await client.post(
                    "/api/v1/auth/login",
                    json={"phone_or_login": users["dpo"]["login"], "mpin": "2468"},
                )
            ).json()["access_token"]

            assert (
                await client.get(
                    "/api/v1/governance/ndgfp-export",
                    headers={"Authorization": f"Bearer {aww_tok}"},
                )
            ).status_code == 403

            cdpo_json_resp = await client.get(
                f"/api/v1/governance/ndgfp-export?format=json&block_id={block_id}",
                headers={"Authorization": f"Bearer {cdpo_tok}"},
            )
            assert cdpo_json_resp.status_code == 200
            payload = cdpo_json_resp.json()
            assert payload["metadata"]["pii_contained"] is False
            assert payload["metadata"]["avg_awc_quality_score"] == pytest.approx(88.5)
            rows_by_village = {r["village_lgd_code"]: r for r in payload["rows"]}
            assert rows_by_village[v_small]["total_beneficiaries"] == "<5"
            assert rows_by_village[v_medium]["total_beneficiaries"] == "<5"
            assert rows_by_village[v_large]["total_beneficiaries"] == 15
            assert "SecretNdgfpChild" not in cdpo_json_resp.text
            assert "SecretNdgfpMother" not in cdpo_json_resp.text

            dpo_csv_resp = await client.get(
                f"/api/v1/governance/ndgfp-export?format=csv&block_id={block_id}",
                headers={"Authorization": f"Bearer {dpo_tok}"},
            )
            assert dpo_csv_resp.status_code == 200
            assert "text/csv" in dpo_csv_resp.headers["content-type"]
            assert "# policy_framework:" in dpo_csv_resp.text
            assert "# pii_contained: false" in dpo_csv_resp.text
            assert "<5" in dpo_csv_resp.text
            assert "SecretNdgfpChild" not in dpo_csv_resp.text
            assert "SecretNdgfpMother" not in dpo_csv_resp.text
    finally:
        async with AsyncSessionLocal() as db:
            await set_system_rls_context(db)
            await db.execute(
                text("DELETE FROM clinical_core.awc_quality_scores WHERE score_id = :sid"),
                {"sid": score_id},
            )
            if pseudonym_ids:
                await db.execute(
                    delete(BeneficiaryPii).where(BeneficiaryPii.pseudonym_id.in_(pseudonym_ids))
                )
                await db.execute(
                    delete(Beneficiary).where(Beneficiary.pseudonym_id.in_(pseudonym_ids))
                )
            u_ids = [u["user_id"] for u in users.values()]
            if u_ids:
                await db.execute(delete(AuthSession).where(AuthSession.user_id.in_(u_ids)))
                await db.execute(delete(User).where(User.user_id.in_(u_ids)))
            await db.commit()
