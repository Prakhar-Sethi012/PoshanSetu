"""Standalone idempotent Phase 3 seed script for Gadchiroli demo data.

Run from backend/:
    python -m scripts.seed_phase3
"""

from __future__ import annotations

import asyncio
from datetime import timedelta
import hashlib
import hmac
from uuid import uuid4

from sqlalchemy import select

from app.auth.models import User
from app.auth.security import hash_mpin
from app.aww.models import (
    AdolescentAssessment,
    AwcDailyStatus,
    AwcDailyTrack,
    HomeVisit,
)
from app.beneficiary.models import (
    AuthorizedNominee,
    BeneficiaryAuthAccount,
    BeneficiaryKycFrs,
    FamilyRegistrationRequest,
    GrievanceTicket,
    HouseholdMember,
)
from app.core.config import get_settings
from app.handovers.models import HandoverAnticollusionAlert
from app.identity.crypto import encrypt_pii, hmac_abha
from app.identity.models import Beneficiary, BeneficiaryPii
from app.identity.service import mint_keyed_pseudonym
from app.oversight.models import SupervisionVisit, WorkerTask
from app.shared.auth_stub import set_system_rls_context
from app.shared.clock import get_now
from app.shared.db import AsyncSessionLocal
from app.stock.models import StockLedgerEntry, StockOrder


def _hmac_phone(phone10: str) -> str:
    secret = get_settings().pseudonym_hmac_secret.encode("utf-8")
    return hmac.new(secret, f"phone:{phone10}".encode("utf-8"), hashlib.sha256).hexdigest()


async def seed_phase3() -> None:
    now = get_now()
    today = now.date()
    target_awc = "AWC-GDC-001"

    async with AsyncSessionLocal() as db:
        await set_system_rls_context(db)

        # Query existing seeded users and beneficiaries
        aww_user = await db.scalar(
            select(User).where(User.role == "AWW", User.awc_id == target_awc).limit(1)
        )
        sup_user = await db.scalar(
            select(User).where(User.role == "SUPERVISOR").limit(1)
        )
        asha_user = await db.scalar(
            select(User).where(User.role == "ASHA").limit(1)
        )
        aww_id = aww_user.user_id if aww_user else "seed-aww-01"
        sup_id = sup_user.user_id if sup_user else "seed-sup-01"
        asha_id = asha_user.user_id if asha_user else "seed-asha-01"

        bens = (
            await db.scalars(
                select(Beneficiary)
                .where(
                    Beneficiary.awc_id == target_awc,
                    Beneficiary.status == "ACTIVE",
                    Beneficiary.deleted_at.is_(None),
                )
                .order_by(Beneficiary.created_at.asc())
                .limit(10)
            )
        ).all()
        block_id = bens[0].block_id if bens else "BLK-GDC-01"
        sector_id = bens[0].sector_id if bens else "GDC-SEC-01"
        village_lgd = bens[0].village_lgd_code if bens else "538401"

        # ---------------------------------------------------------------------
        # 1. Beneficiary Auth Account, Household Links, KYC, Nominee & Reg Req
        # ---------------------------------------------------------------------
        demo_phone = "9876543210"
        phone_hmac = _hmac_phone(demo_phone)
        account = await db.scalar(
            select(BeneficiaryAuthAccount).where(
                BeneficiaryAuthAccount.phone_hmac == phone_hmac
            )
        )
        if account is None:
            mpin_hash, mpin_salt = hash_mpin("1234")
            account = BeneficiaryAuthAccount(
                account_id="ACC-DEMO-GDC-01",
                phone_hmac=phone_hmac,
                phone_enc=encrypt_pii(demo_phone),
                phone_last4="3210",
                mpin_hash=mpin_hash,
                mpin_salt=mpin_salt,
                preferred_locale="en",
                sms_prefs_json={
                    "complaint_updates": True,
                    "ration_reminders": True,
                    "vaccine_reminders": True,
                    "checkup_reminders": True,
                },
                is_active=True,
            )
            db.add(account)
            await db.flush()

        for idx, ben in enumerate(bens[:4]):
            existing_hm = await db.scalar(
                select(HouseholdMember).where(
                    HouseholdMember.account_id == account.account_id,
                    HouseholdMember.pseudonym_id == ben.pseudonym_id,
                )
            )
            if existing_hm is None:
                db.add(
                    HouseholdMember(
                        link_id=f"HM-SEED-{idx + 1:02d}",
                        account_id=account.account_id,
                        pseudonym_id=ben.pseudonym_id,
                        relation="MOTHER" if ben.beneficiary_type in {"PREGNANT", "LACTATING"} else "CHILD",
                        category=ben.beneficiary_type,
                    )
                )

        existing_kyc = await db.scalar(
            select(BeneficiaryKycFrs).where(
                BeneficiaryKycFrs.kyc_id == "KYC-SEED-01"
            )
        )
        if existing_kyc is None:
            db.add(
                BeneficiaryKycFrs(
                    kyc_id="KYC-SEED-01",
                    account_id=account.account_id,
                    pseudonym_id=bens[0].pseudonym_id if bens else None,
                    id_type="ABHA",
                    id_hmac_token=hmac_abha("91000000009876"),
                    id_last4="9876",
                    ekyc_verified_at=now,
                    frs_enrolled_at=now,
                    biometric_consent_given=True,
                )
            )

        existing_nom = await db.scalar(
            select(AuthorizedNominee).where(
                AuthorizedNominee.nominee_id == "NOM-SEED-01"
            )
        )
        if existing_nom is None:
            db.add(
                AuthorizedNominee(
                    nominee_id="NOM-SEED-01",
                    account_id=account.account_id,
                    pseudonym_id=bens[0].pseudonym_id if bens else None,
                    nominee_name_enc=encrypt_pii("Kamala Devi"),
                    nominee_phone_enc=encrypt_pii("9822001122"),
                    nominee_phone_last4="1122",
                    relation="Grandmother",
                    verified_at=now,
                    is_active=True,
                )
            )

        existing_freg = await db.scalar(
            select(FamilyRegistrationRequest).where(
                FamilyRegistrationRequest.request_id == "FREQ-SEED-01"
            )
        )
        if existing_freg is None:
            db.add(
                FamilyRegistrationRequest(
                    request_id="FREQ-SEED-01",
                    account_id=account.account_id,
                    awc_id=target_awc,
                    category="CHILD_6M_3Y",
                    beneficiary_name_enc=encrypt_pii("Aarav Demo"),
                    guardian_name_enc=encrypt_pii("Savita Demo"),
                    phone_last4="3210",
                    phone_enc=encrypt_pii(demo_phone),
                    payload_json={"dob": (today - timedelta(days=400)).isoformat(), "sex": "M"},
                    status="PENDING",
                )
            )

        # ---------------------------------------------------------------------
        # 2. AWW Daily Status, Daily Tracks, Home Visit, Adolescent & Stock
        # ---------------------------------------------------------------------
        existing_status = await db.scalar(
            select(AwcDailyStatus).where(
                AwcDailyStatus.awc_id == target_awc,
                AwcDailyStatus.session_date == today,
            )
        )
        if existing_status is None:
            db.add(
                AwcDailyStatus(
                    status_id=f"AST-SEED-{today.strftime('%Y%m%d')}",
                    awc_id=target_awc,
                    session_date=today,
                    is_open=True,
                    photo_media_id="MED-SEED-CENTRE-OPEN",
                    gps_lat=20.184,
                    gps_lon=80.003,
                    recorded_by=aww_id,
                    recorded_at=now,
                )
            )

        child_3_6 = [
            b
            for b in bens
            if b.beneficiary_type == "CHILD" and 1095 <= (today - b.dob).days <= 2192
        ]
        for idx, child in enumerate(child_3_6[:2]):
            existing_trk = await db.scalar(
                select(AwcDailyTrack).where(
                    AwcDailyTrack.awc_id == target_awc,
                    AwcDailyTrack.pseudonym_id == child.pseudonym_id,
                    AwcDailyTrack.track_date == today,
                )
            )
            if existing_trk is None:
                db.add(
                    AwcDailyTrack(
                        track_id=f"TRK-SEED-{idx + 1:02d}-{today.strftime('%Y%m%d')}",
                        awc_id=target_awc,
                        pseudonym_id=child.pseudonym_id,
                        track_date=today,
                        verified_by="PARENT",
                        attendance=True,
                        morning_snack=True,
                        hot_cooked_meal=idx == 0,
                        updated_by=aww_id,
                        updated_at=now,
                    )
                )

        if bens:
            existing_hv = await db.scalar(
                select(HomeVisit).where(HomeVisit.visit_id == "HV-SEED-01")
            )
            if existing_hv is None:
                db.add(
                    HomeVisit(
                        visit_id="HV-SEED-01",
                        pseudonym_id=bens[0].pseudonym_id,
                        awc_id=target_awc,
                        actor_user_id=aww_id,
                        visited_at=now - timedelta(days=1),
                        checklist_json={
                            "feeding_counselled": True,
                            "hygiene_checked": True,
                            "danger_signs_checked": True,
                            "followup_agreed": True,
                        },
                        gps_lat=20.184,
                        gps_lon=80.003,
                        notes="Seeded Phase 3 AWW home visit",
                    )
                )

        adol_src = "ADOL-SEED-01"
        adol_pid = mint_keyed_pseudonym(block_id, target_awc, adol_src)
        existing_adol = await db.scalar(
            select(Beneficiary).where(Beneficiary.pseudonym_id == adol_pid)
        )
        if existing_adol is None:
            adol_dob = today - timedelta(days=15 * 365)
            db.add(
                Beneficiary(
                    pseudonym_id=adol_pid,
                    source_child_ref=adol_src,
                    awc_id=target_awc,
                    village_lgd_code=village_lgd,
                    sector_id=sector_id,
                    block_id=block_id,
                    district_id="GDC",
                    sex="F",
                    dob=adol_dob,
                    beneficiary_type="ADOLESCENT",
                    status="ACTIVE",
                    school_going_flag=True,
                )
            )
            await db.flush()
            db.add(
                BeneficiaryPii(
                    pseudonym_id=adol_pid,
                    child_name_enc=encrypt_pii("Priya Meshram").encode("utf-8"),
                    mother_name_enc=encrypt_pii("Sunita Meshram").encode("utf-8"),
                    dob_enc=encrypt_pii(adol_dob.isoformat()).encode("utf-8"),
                    village_lgd_code=village_lgd,
                    dob_year=adol_dob.year,
                )
            )

        existing_aa = await db.scalar(
            select(AdolescentAssessment).where(
                AdolescentAssessment.assessment_id == "ADOLA-SEED-01"
            )
        )
        if existing_aa is None:
            db.add(
                AdolescentAssessment(
                    assessment_id="ADOLA-SEED-01",
                    pseudonym_id=adol_pid,
                    awc_id=target_awc,
                    assessed_date=today,
                    weight_kg=42.5,
                    height_cm=152.0,
                    bmi=round(42.5 / (1.52 ** 2), 2),
                    hb_g_dl=10.4,
                    ifa_tablets_given=4,
                    school_going_flag=True,
                    recorded_by=aww_id,
                )
            )

        seed_stock = [
            ("STK-SEED-AWC-THR", "AWC", target_awc, "THR", 80),
            ("STK-SEED-AWC-RUTF", "AWC", target_awc, "RUTF", 45),
            ("STK-SEED-AWC-IFA", "AWC", target_awc, "IFA", 120),
            ("STK-SEED-BLK-RUTF", "BLOCK", block_id, "RUTF", 300),
            ("STK-SEED-BLK-IFA", "BLOCK", block_id, "IFA", 500),
            ("STK-SEED-BLK-F75", "BLOCK", block_id, "F75_F100", 60),
        ]
        for eid, stype, sid, itype, qty in seed_stock:
            if (
                await db.scalar(
                    select(StockLedgerEntry).where(StockLedgerEntry.entry_id == eid)
                )
                is None
            ):
                db.add(
                    StockLedgerEntry(
                        entry_id=eid,
                        scope_type=stype,
                        scope_id=sid,
                        item_type=itype,
                        txn_type="RECEIVE",
                        delta_units=qty,
                        balance_after=qty,
                        batch_id=f"BATCH-{itype}-01",
                        notes="Initial Phase 3 seed stock",
                        recorded_by=aww_id if stype == "AWC" else sup_id,
                        recorded_at=now - timedelta(days=2),
                    )
                )

        if (
            await db.scalar(
                select(StockOrder).where(StockOrder.order_id == "ORD-SEED-01")
            )
            is None
        ):
            db.add(
                StockOrder(
                    order_id="ORD-SEED-01",
                    scope_type="AWC",
                    scope_id=target_awc,
                    item_type="RUTF",
                    requested_qty=50,
                    received_qty=0,
                    status="ORDERED",
                    ordered_by=aww_id,
                    notes="Seeded replenishment order",
                    ordered_at=now - timedelta(days=1),
                )
            )

        # ---------------------------------------------------------------------
        # 3. Oversight Visits, Worker Tasks, Grievances & Fraud Alert
        # ---------------------------------------------------------------------
        if (
            await db.scalar(
                select(SupervisionVisit).where(
                    SupervisionVisit.visit_id == "SUPV-SEED-01"
                )
            )
            is None
        ):
            db.add(
                SupervisionVisit(
                    visit_id="SUPV-SEED-01",
                    awc_id=target_awc,
                    sector_id=sector_id,
                    block_id=block_id,
                    inspector_user_id=sup_id,
                    inspector_role="SUPERVISOR",
                    visited_at=now - timedelta(days=2),
                    checklist_json={
                        "scale_calibrated": True,
                        "stadiometer_intact": True,
                        "thr_register_updated": True,
                        "rutf_stored_hygienically": True,
                        "clean_drinking_water": True,
                        "growth_charts_plotted": True,
                        "vhnd_schedule_displayed": True,
                        "sam_followup_current": False,
                    },
                    score_pct=88,
                    notes="Routine Gadchiroli sector inspection",
                )
            )

        for tid, to_uid, to_role, note in [
            ("TSK-SEED-AWW-01", aww_id, "AWW", "Follow up on pending THR stock count"),
            ("TSK-SEED-ASHA-01", asha_id, "ASHA", "Conduct HBNC home visit for LBW infant"),
        ]:
            if (
                await db.scalar(
                    select(WorkerTask).where(WorkerTask.task_id == tid)
                )
                is None
            ):
                db.add(
                    WorkerTask(
                        task_id=tid,
                        awc_id=target_awc,
                        from_user_id=sup_id,
                        from_role="SUPERVISOR",
                        to_user_id=to_uid,
                        to_role=to_role,
                        note_text=note,
                        due_date=today + timedelta(days=2),
                        done=False,
                    )
                )

        if (
            await db.scalar(
                select(GrievanceTicket).where(
                    GrievanceTicket.ticket_id == "GRV-SEED-01"
                )
            )
            is None
        ):
            db.add(
                GrievanceTicket(
                    ticket_id="GRV-SEED-01",
                    account_id=account.account_id,
                    pseudonym_id=bens[0].pseudonym_id if bens else None,
                    awc_id=target_awc,
                    sector_id=sector_id,
                    category="Delayed THR / Ration",
                    description="THR packet for this month has not been received yet.",
                    sms_updates=True,
                    status="OPEN",
                    timeline_json=[
                        {
                            "event": "SUBMITTED",
                            "at": now.isoformat(),
                            "by": account.account_id,
                        }
                    ],
                )
            )

        existing_alert = await db.scalar(
            select(HandoverAnticollusionAlert)
            .where(HandoverAnticollusionAlert.status == "OPEN")
            .limit(1)
        )
        if existing_alert is None:
            db.add(
                HandoverAnticollusionAlert(
                    alert_id=f"FRD-SEED-{uuid4().hex[:6].upper()}",
                    aww_user_id=aww_id,
                    pseudonym_id=bens[0].pseudonym_id if bens else None,
                    awc_id=target_awc,
                    indicator_code="FALLBACK_SPIKE",
                    severity="MEDIUM",
                    details_json={"fallback_pct": 42, "window_days": 14},
                    status="OPEN",
                )
            )

        await db.commit()
        print("SEED PHASE 3 OK")


if __name__ == "__main__":
    asyncio.run(seed_phase3())
