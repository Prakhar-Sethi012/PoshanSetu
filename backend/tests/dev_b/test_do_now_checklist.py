from __future__ import annotations

from datetime import date, timedelta
from uuid import uuid4

from httpx import ASGITransport, AsyncClient
import pytest
from sqlalchemy import delete

from app.auth.models import AuthSession, User
from app.auth.security import hash_mpin
from app.cases.models import CaseRecord
from app.cdpo.models import AwcDirectory
from app.clinical.do_now import build_do_now_checklist
from app.clinical.models import MaternalProfile
from app.identity.models import Beneficiary, MotherChildLink
from app.main import app
from app.ml_ranker.models import MlRiskScore
from app.shared.auth_stub import set_system_rls_context
from app.shared.clock import get_now
from app.shared.db import AsyncSessionLocal, engine
from app.shared.enums import ClinicalFlag, Role


def test_build_do_now_checklist_layer1_protocols_and_layer2_shap_caps() -> None:
    # 1. Diarrhoea + SAM_UNCOMPLICATED + 3 SHAP reasons -> max 3 PROTOCOL + max 2 AI_BARRIER = 5
    res1 = build_do_now_checklist(
        pseudonym_id="PS-TEST-01",
        case_id="CASE-TEST-01",
        age_months=18.0,
        flags=[ClinicalFlag.SAM_UNCOMPLICATED.value],
        danger_signs=["diarrhoea"],
        shap_reasons=[
            "High PHC distance (14.2 km)",
            "Prior missed followups (2)",
            "No household phone registered",
        ],
        dropout_risk_prob=0.742,
    )
    proto = [i for i in res1.items if i.layer == "PROTOCOL"]
    ai = [i for i in res1.items if i.layer == "AI_BARRIER"]
    assert len(res1.items) == 5
    assert len(proto) == 3
    assert len(ai) == 2
    assert res1.dropout_risk_pct == 74.2
    assert proto[0].title == "Provide ORS-Zinc kit & check dehydration"
    assert proto[1].title == "Counsel mother on post-stool ORS dosing"
    assert proto[2].title == "Confirm same-day Supervisor re-weighing"
    assert ai[0].title == "Arrange transport/escort & verify referral slip"
    assert ai[1].title == "Pair household with Buddy Mother"

    # 2. Infant < 6 months with feeding difficulty: no MUAC / no RUTF appetite test
    res_infant = build_do_now_checklist(
        pseudonym_id="PS-TEST-02",
        age_months=3.5,
        flags=[ClinicalFlag.SAM_UNCOMPLICATED.value],
        danger_signs=["feeding_difficulty"],
        shap_reasons=["Monsoon flood corridor", "Maternal anaemia during pregnancy"],
        dropout_risk_prob=0.5,
    )
    titles_inf = [i.title for i in res_infant.items]
    assert "Weight & oedema check only (MUAC blocked <6m)" in titles_inf
    assert "Verify breastfeeding latch & 8+ feeds/day" in titles_inf
    assert "Run weight-based Appetite Test (75% pass rule)" not in titles_inf
    assert "Lock seasonal migration contact & Child QR" in titles_inf
    assert "Extra early-growth & breastfeeding watch" in titles_inf

    # 3. Measurement-only SAM >= 6m alone -> Supervisor re-weighing + 75% Appetite Test
    res_sam = build_do_now_checklist(
        pseudonym_id="PS-TEST-03",
        age_months=14.0,
        flags=[ClinicalFlag.SAM_UNCOMPLICATED.value],
        shap_reasons=["Missing phone contact"],
    )
    assert [i.title for i in res_sam.items] == [
        "Confirm same-day Supervisor re-weighing",
        "Run weight-based Appetite Test (75% pass rule)",
        "Use printed slip & offline/ASHA co-sign",
    ]

    # 4. Post-discharge + MAM early warning + Maternal anaemia + Routine fallback
    res_pd = build_do_now_checklist(
        pseudonym_id="PS-TEST-04",
        case_status="POST_DISCHARGE_FOLLOWUP",
    )
    assert [i.title for i in res_pd.items] == [
        "Compare today's weight vs NRC discharge weight",
        "Verify RUTF continuation & oedema check",
    ]

    res_mam = build_do_now_checklist(
        pseudonym_id="PS-TEST-05",
        flags=[ClinicalFlag.FALTERING_WEIGHT_2M.value],
    )
    assert [i.title for i in res_mam.items] == [
        "7-day dietary recall (meals + oil/protein)",
        "Lock 7-day centre re-weighing date",
    ]

    res_pw = build_do_now_checklist(
        pseudonym_id="PS-TEST-06",
        flags=[ClinicalFlag.PW_SEVERE_ANAEMIA.value],
    )
    assert [i.title for i in res_pw.items] == [
        "Verify IFA tablet stock & daily intake",
        "Book next PHC ANC checkup & Hb test",
    ]
    assert all(i.priority == "HIGH" for i in res_pw.items)

    res_fallback = build_do_now_checklist(pseudonym_id="PS-TEST-07", age_months=24.0)
    assert [i.title for i in res_fallback.items] == ["Routine growth & dietary diversity check"]


@pytest.mark.asyncio
async def test_do_now_checklist_endpoints_rbac_and_maternal_carry_forward() -> None:
    tag = uuid4().hex[:6]
    awc_id = f"AWC-DN-{tag}"
    sector_id = f"SEC-DN-{tag}"
    block_id = f"BLK-DN-{tag}"
    district_id = f"DIST-DN-{tag}"
    phc_id = f"PHC-DN-{tag}"
    village = "599301"

    aww_uid = f"dn-aww-{tag}"
    dpo_uid = f"dn-dpo-{tag}"
    child_pid = f"PS-DN-CH-{tag}"
    mother_pid = f"PS-DN-MO-{tag}"
    case_id = f"CASE-DN-{tag}"
    eval_id = f"EVL-DN-{tag}"
    score_id = f"ML-DN-{tag}"
    link_id = f"MCL-DN-{tag}"
    mpin = "2468"
    mpin_hash, mpin_salt = hash_mpin(mpin)
    now = get_now()
    child_dob = now.date() - timedelta(days=270)  # ~9 months (<12m maternal carry-forward)

    try:
        async with AsyncSessionLocal() as db:
            await set_system_rls_context(db)
            db.add(
                AwcDirectory(
                    awc_id=awc_id,
                    awc_name="Do-Now Test Centre",
                    village_lgd_code=village,
                    sector_id=sector_id,
                    block_id=block_id,
                    phc_id=phc_id,
                    district_id=district_id,
                    is_active=True,
                    created_by="test-do-now",
                )
            )
            for uid, role, u_awc, u_sec, u_blk in [
                (aww_uid, Role.AWW, awc_id, sector_id, block_id),
                (dpo_uid, Role.DPO, None, None, None),
            ]:
                db.add(
                    User(
                        user_id=uid,
                        phone_or_login=uid,
                        mpin_hash=mpin_hash,
                        mpin_salt=mpin_salt,
                        role=role.value,
                        awc_id=u_awc,
                        village_lgd_code=village if u_awc else None,
                        sector_id=u_sec,
                        block_id=u_blk,
                        district_id=district_id,
                        full_name=uid,
                        preferred_locale="en",
                        is_active=True,
                    )
                )

            db.add(
                Beneficiary(
                    pseudonym_id=mother_pid,
                    source_child_ref=f"REF-{mother_pid}",
                    awc_id=awc_id,
                    village_lgd_code=village,
                    sector_id=sector_id,
                    block_id=block_id,
                    district_id=district_id,
                    dob=date(1998, 4, 1),
                    sex="F",
                    beneficiary_type="PREGNANT_WOMAN",
                    status="ACTIVE",
                )
            )
            db.add(
                Beneficiary(
                    pseudonym_id=child_pid,
                    source_child_ref=f"REF-{child_pid}",
                    awc_id=awc_id,
                    village_lgd_code=village,
                    sector_id=sector_id,
                    block_id=block_id,
                    district_id=district_id,
                    dob=child_dob,
                    sex="F",
                    beneficiary_type="CHILD",
                    status="ACTIVE",
                )
            )
            await db.flush()

            db.add(
                MaternalProfile(
                    mother_pseudonym_id=mother_pid,
                    awc_id=awc_id,
                    village_lgd_code=village,
                    hb_g_dl=6.4,
                    status="LACTATING",
                )
            )
            db.add(
                MotherChildLink(
                    link_id=link_id,
                    mother_pseudonym_id=mother_pid,
                    child_pseudonym_id=child_pid,
                    link_method="BIRTH_LINK",
                    match_probability=1.0,
                )
            )
            db.add(
                CaseRecord(
                    case_id=case_id,
                    pseudonym_id=child_pid,
                    awc_id=awc_id,
                    village_lgd_code=village,
                    sector_id=sector_id,
                    block_id=block_id,
                    phc_id=phc_id,
                    status="CONFIRMED_CASE",
                    tier1_primary_flag=ClinicalFlag.SAM_UNCOMPLICATED.value,
                    care_level="AWC_CMAM",
                    is_express_lane=False,
                    is_overflow_queue=False,
                    owner_user_id=aww_uid,
                    owner_role=Role.AWW.value,
                    sla_due_at=now + timedelta(hours=12),
                )
            )
            db.add(
                MlRiskScore(
                    score_id=score_id,
                    pseudonym_id=child_pid,
                    priority_rank_score=84.5,
                    referral_dropout_prob=0.68,
                    shap_reasons_json=["High distance to PHC (11.5 km)"],
                    model_version="test-v1",
                    mode="MOCK",
                    scored_at=now,
                )
            )
            await db.commit()

        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://testserver"
        ) as client:
            aww_tok = (
                await client.post("/api/v1/auth/login", json={"phone_or_login": aww_uid, "mpin": mpin})
            ).json()["access_token"]
            dpo_tok = (
                await client.post("/api/v1/auth/login", json={"phone_or_login": dpo_uid, "mpin": mpin})
            ).json()["access_token"]

            aww_hdr = {"Authorization": f"Bearer {aww_tok}"}
            dpo_hdr = {"Authorization": f"Bearer {dpo_tok}"}

            # DPO rejected with 403
            r_dpo = await client.get(
                f"/api/v1/clinical/cases/{case_id}/do-now-checklist", headers=dpo_hdr
            )
            assert r_dpo.status_code == 403

            # Case endpoint returns SAM protocol tasks + distance SHAP + maternal anaemia carry-forward
            r_case = await client.get(
                f"/api/v1/clinical/cases/{case_id}/do-now-checklist", headers=aww_hdr
            )
            assert r_case.status_code == 200, r_case.text
            body = r_case.json()
            assert body["case_id"] == case_id
            assert body["pseudonym_id"] == child_pid
            assert body["dropout_risk_pct"] == 68.0
            titles = [item["title"] for item in body["items"]]
            assert "Confirm same-day Supervisor re-weighing" in titles
            assert "Run weight-based Appetite Test (75% pass rule)" in titles
            assert "Arrange transport/escort & verify referral slip" in titles
            assert "Extra early-growth & breastfeeding watch" in titles

            # Beneficiary endpoint resolves same active case + checklist
            r_ben = await client.get(
                f"/api/v1/clinical/beneficiaries/{child_pid}/do-now-checklist", headers=aww_hdr
            )
            assert r_ben.status_code == 200, r_ben.text
            assert r_ben.json() == body
    finally:
        async with AsyncSessionLocal() as db:
            await set_system_rls_context(db)
            await db.execute(delete(MlRiskScore).where(MlRiskScore.score_id == score_id))
            await db.execute(delete(CaseRecord).where(CaseRecord.case_id == case_id))
            await db.execute(delete(MotherChildLink).where(MotherChildLink.link_id == link_id))
            await db.execute(
                delete(MaternalProfile).where(MaternalProfile.mother_pseudonym_id == mother_pid)
            )
            await db.execute(
                delete(Beneficiary).where(Beneficiary.pseudonym_id.in_([child_pid, mother_pid]))
            )
            await db.execute(delete(AwcDirectory).where(AwcDirectory.awc_id == awc_id))
            await db.execute(delete(AuthSession).where(AuthSession.user_id.in_([aww_uid, dpo_uid])))
            await db.execute(delete(User).where(User.user_id.in_([aww_uid, dpo_uid])))
            await db.commit()
        await engine.dispose()
