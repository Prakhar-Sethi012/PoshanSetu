"""Standalone idempotent 4x7 isolated sandbox seeder (SB1..SB4).

Creates 4 completely isolated tenant trees (DIST-SB{i} / BLK-SB{i} / PHC-SB{i} /
SEC-SB{i} / AWC-SB{i}-001..003) with 7 role accounts each (28 accounts total)
and realistic child, maternal, adolescent, Splink, stock, grievance, and watch
data prefixed by SB{i}-. Never modifies Gadchiroli (GDC) cohort rows.
"""

from __future__ import annotations

import argparse
import asyncio
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from pathlib import Path
import sys
from typing import Any

from sqlalchemy import delete, text
from sqlalchemy.ext.asyncio import AsyncSession

_BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(_BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(_BACKEND_DIR))

from app.asha.models import VhsndMobilization  # noqa: E402
from app.auth.models import User  # noqa: E402
from app.auth.security import hash_mpin  # noqa: E402
from app.aww.models import AdolescentAssessment  # noqa: E402
from app.beneficiary.models import (  # noqa: E402
    BeneficiaryAuthAccount,
    GrievanceTicket,
    HouseholdMember,
)
from app.beneficiary.service import _hmac_phone  # noqa: E402
from app.cases.models import CaseEvent, CaseRecord, MeasurementReadOnly, PostDischargeTask  # noqa: E402
from app.cdpo.models import AwcDirectory, CdpoWatchAction  # noqa: E402
from app.clinical.models import (  # noqa: E402
    AncIntervention,
    ClinicalEvaluation,
    MaternalAncVisit,
    MaternalProfile,
)
from app.handovers.models import HandoverAnticollusionAlert  # noqa: E402
from app.identity.crypto import encrypt_pii  # noqa: E402
from app.identity.models import (  # noqa: E402
    Beneficiary,
    BeneficiaryPii,
    GuardianContact,
    SplinkReviewQueue,
)
from app.oversight.models import SupervisionVisit  # noqa: E402
from app.shared.auth_stub import set_system_rls_context  # noqa: E402
from app.shared.clock import get_now  # noqa: E402
from app.shared.db import AsyncSessionLocal, engine  # noqa: E402
from app.shared.enums import CareLevel, CaseStatus, ClinicalFlag, Role  # noqa: E402
from app.stock.models import StockLedgerEntry, StockOrder  # noqa: E402


@dataclass(frozen=True)
class SandboxCredential:
    sandbox: str
    district_id: str
    block_id: str
    phc_id: str
    sector_id: str
    awc_id: str | None
    role: str
    username: str
    mobile: str
    mpin: str
    user_id: str


def build_sandbox_credentials() -> list[SandboxCredential]:
    """Return deterministic 4x7 credentials descriptor table (28 total accounts)."""
    creds: list[SandboxCredential] = []
    for idx in range(1, 5):
        sb = f"SB{idx}"
        mpin = str(idx) * 4
        district_id = f"DIST-{sb}"
        block_id = f"BLK-{sb}"
        phc_id = f"PHC-{sb}"
        sector_id = f"SEC-{sb}"
        awc1 = f"AWC-{sb}-001"
        specs = [
            ("AWW", f"aww{idx}", f"910000{idx}001", awc1, f"sb{idx}-aww"),
            ("ASHA", f"asha{idx}", f"910000{idx}002", awc1, f"sb{idx}-asha"),
            ("SUPERVISOR", f"sup{idx}", f"910000{idx}003", None, f"sb{idx}-sup"),
            ("PHC_MO", f"doc{idx}", f"910000{idx}004", None, f"sb{idx}-doc"),
            ("CDPO", f"cdpo{idx}", f"910000{idx}005", None, f"sb{idx}-cdpo"),
            ("DPO", f"dpo{idx}", f"910000{idx}006", None, f"sb{idx}-dpo"),
            ("BENEFICIARY", f"fam{idx}", f"910000{idx}007", awc1, f"ACC-{sb}-FAM"),
        ]
        for role, username, mobile, awc, uid in specs:
            creds.append(
                SandboxCredential(
                    sandbox=sb,
                    district_id=district_id,
                    block_id=block_id,
                    phc_id=phc_id,
                    sector_id=sector_id,
                    awc_id=awc,
                    role=role,
                    username=username,
                    mobile=mobile,
                    mpin=mpin,
                    user_id=uid,
                )
            )
    return creds


async def _cleanup_sandbox(db: AsyncSession, sb: str) -> None:
    """Delete only rows created by this sandbox prefix in strict child-before-parent order."""
    pid_prefix = f"PS-{sb}-%"
    user_prefix = f"sb{sb[2:]}-%"
    awc_prefix = f"AWC-{sb}-%"
    blk_id = f"BLK-{sb}"
    acc_id = f"ACC-{sb}-FAM"
    acc_prefix = f"ACC-{sb}-%"
    case_prefix = f"CASE-{sb}-%"

    # 1. Auth/Notification logs & OTP challenges
    await db.execute(
        text(
            "DELETE FROM clinical_core.otp_challenges "
            "WHERE beneficiary_id LIKE :pid_p OR ref_id LIKE :ref_p"
        ),
        {"pid_p": pid_prefix, "ref_p": f"%{sb}%"},
    )
    await db.execute(
        text("DELETE FROM clinical_core.notification_logs WHERE beneficiary_pseudonym_id LIKE :pid_p"),
        {"pid_p": pid_prefix},
    )

    # 2. Children of handover_events and cases (cdpo_watch_actions holds FKs to BOTH cases & handover_events)
    await db.execute(
        text(
            "DELETE FROM clinical_core.cdpo_watch_actions "
            "WHERE case_id LIKE :case_p OR awc_id LIKE :awc_p OR block_id = :blk OR actor_user_id LIKE :usr_p "
            "OR handover_id IN ("
            "  SELECT handover_id FROM clinical_core.handover_events WHERE pseudonym_id LIKE :pid_p OR awc_id LIKE :awc_p"
            ")"
        ),
        {
            "case_p": case_prefix,
            "awc_p": awc_prefix,
            "blk": blk_id,
            "usr_p": user_prefix,
            "pid_p": pid_prefix,
        },
    )
    await db.execute(
        text(
            "DELETE FROM clinical_core.handover_anticollusion_alerts "
            "WHERE awc_id LIKE :awc_p OR pseudonym_id LIKE :pid_p "
            "OR handover_id IN ("
            "  SELECT handover_id FROM clinical_core.handover_events WHERE pseudonym_id LIKE :pid_p OR awc_id LIKE :awc_p"
            ")"
        ),
        {"awc_p": awc_prefix, "pid_p": pid_prefix},
    )
    await db.execute(
        text("DELETE FROM clinical_core.handover_events WHERE pseudonym_id LIKE :pid_p OR awc_id LIKE :awc_p"),
        {"pid_p": pid_prefix, "awc_p": awc_prefix},
    )
    await db.execute(
        text("DELETE FROM clinical_core.shadow_alert_logs WHERE case_id LIKE :case_p OR block_id = :blk"),
        {"case_p": case_prefix, "blk": blk_id},
    )
    await db.execute(
        text(
            "DELETE FROM clinical_core.post_discharge_tasks "
            "WHERE pseudonym_id LIKE :pid_p OR case_id LIKE :case_p"
        ),
        {"pid_p": pid_prefix, "case_p": case_prefix},
    )
    await db.execute(
        text("DELETE FROM clinical_core.case_events WHERE case_id LIKE :case_p"),
        {"case_p": case_prefix},
    )
    await db.execute(
        text(
            "DELETE FROM clinical_core.asha_visits "
            "WHERE pseudonym_id LIKE :pid_p OR case_id LIKE :case_p"
        ),
        {"pid_p": pid_prefix, "case_p": case_prefix},
    )
    await db.execute(
        text(
            "DELETE FROM clinical_core.home_visits "
            "WHERE pseudonym_id LIKE :pid_p OR awc_id LIKE :awc_p OR case_id LIKE :case_p"
        ),
        {"pid_p": pid_prefix, "awc_p": awc_prefix, "case_p": case_prefix},
    )
    await db.execute(
        text(
            "DELETE FROM clinical_core.cases "
            "WHERE case_id LIKE :case_p OR pseudonym_id LIKE :pid_p OR awc_id LIKE :awc_p"
        ),
        {"case_p": case_prefix, "pid_p": pid_prefix, "awc_p": awc_prefix},
    )

    # 3. Maternal & adolescent child tables
    await db.execute(
        text("DELETE FROM clinical_core.anc_interventions WHERE mother_pseudonym_id LIKE :pid_p OR awc_id LIKE :awc_p"),
        {"pid_p": pid_prefix, "awc_p": awc_prefix},
    )
    await db.execute(
        text("DELETE FROM clinical_core.maternal_anc_visits WHERE mother_pseudonym_id LIKE :pid_p OR awc_id LIKE :awc_p"),
        {"pid_p": pid_prefix, "awc_p": awc_prefix},
    )
    await db.execute(
        text("DELETE FROM clinical_core.maternal_profiles WHERE mother_pseudonym_id LIKE :pid_p OR awc_id LIKE :awc_p"),
        {"pid_p": pid_prefix, "awc_p": awc_prefix},
    )
    await db.execute(
        text("DELETE FROM clinical_core.adolescent_assessments WHERE pseudonym_id LIKE :pid_p OR awc_id LIKE :awc_p"),
        {"pid_p": pid_prefix, "awc_p": awc_prefix},
    )

    # 4. Measurement & quality child tables -> measurements
    await db.execute(
        text(
            "DELETE FROM clinical_core.clinical_evaluations "
            "WHERE pseudonym_id LIKE :pid_p "
            "OR measurement_id IN ("
            "  SELECT measurement_id FROM clinical_core.measurements WHERE pseudonym_id LIKE :pid_p OR awc_id LIKE :awc_p"
            ")"
        ),
        {"pid_p": pid_prefix, "awc_p": awc_prefix},
    )
    await db.execute(
        text(
            "DELETE FROM clinical_core.quality_flags "
            "WHERE measurement_id IN ("
            "  SELECT measurement_id FROM clinical_core.measurements WHERE pseudonym_id LIKE :pid_p OR awc_id LIKE :awc_p"
            ")"
        ),
        {"pid_p": pid_prefix, "awc_p": awc_prefix},
    )
    await db.execute(
        text("DELETE FROM clinical_core.measurements WHERE pseudonym_id LIKE :pid_p OR awc_id LIKE :awc_p"),
        {"pid_p": pid_prefix, "awc_p": awc_prefix},
    )

    # 5. Remaining beneficiary/AWC/user dependent tables
    await db.execute(
        text("DELETE FROM clinical_core.immunization_records WHERE pseudonym_id LIKE :pid_p OR awc_id LIKE :awc_p"),
        {"pid_p": pid_prefix, "awc_p": awc_prefix},
    )
    await db.execute(
        text("DELETE FROM clinical_core.community_muac_screenings WHERE pseudonym_id LIKE :pid_p"),
        {"pid_p": pid_prefix},
    )
    await db.execute(
        text("DELETE FROM clinical_core.vhsnd_mobilizations WHERE awc_id LIKE :awc_p"),
        {"awc_p": awc_prefix},
    )
    await db.execute(
        text("DELETE FROM clinical_core.ml_risk_scores WHERE pseudonym_id LIKE :pid_p"),
        {"pid_p": pid_prefix},
    )
    await db.execute(
        text(
            "DELETE FROM clinical_core.birth_records "
            "WHERE mother_pseudonym_id LIKE :pid_p OR child_pseudonym_id LIKE :pid_p OR awc_id LIKE :awc_p"
        ),
        {"pid_p": pid_prefix, "awc_p": awc_prefix},
    )
    await db.execute(
        text(
            "DELETE FROM clinical_core.mother_child_links "
            "WHERE mother_pseudonym_id LIKE :pid_p OR child_pseudonym_id LIKE :pid_p"
        ),
        {"pid_p": pid_prefix},
    )
    await db.execute(
        text("DELETE FROM clinical_core.child_qr_cards WHERE pseudonym_id LIKE :pid_p OR awc_id LIKE :awc_p"),
        {"pid_p": pid_prefix, "awc_p": awc_prefix},
    )
    await db.execute(
        text("DELETE FROM clinical_core.dpdp_erasure_requests WHERE pseudonym_id LIKE :pid_p"),
        {"pid_p": pid_prefix},
    )
    await db.execute(
        text(
            "DELETE FROM clinical_core.splink_review_queue "
            "WHERE review_id LIKE :rev_p OR left_pseudonym_id LIKE :pid_p OR right_pseudonym_id LIKE :pid_p"
        ),
        {"rev_p": f"SPL-{sb}-%", "pid_p": pid_prefix},
    )
    await db.execute(
        text("DELETE FROM clinical_core.supervision_visits WHERE block_id = :blk OR awc_id LIKE :awc_p"),
        {"blk": blk_id, "awc_p": awc_prefix},
    )
    await db.execute(
        text("DELETE FROM clinical_core.worker_tasks WHERE awc_id LIKE :awc_p"),
        {"awc_p": awc_prefix},
    )
    await db.execute(
        text(
            "DELETE FROM clinical_core.grievance_tickets "
            "WHERE awc_id LIKE :awc_p OR account_id = :acc OR account_id LIKE :acc_p OR pseudonym_id LIKE :pid_p"
        ),
        {"awc_p": awc_prefix, "acc": acc_id, "acc_p": acc_prefix, "pid_p": pid_prefix},
    )
    await db.execute(
        text(
            "DELETE FROM clinical_core.family_registration_requests "
            "WHERE awc_id LIKE :awc_p OR account_id = :acc OR account_id LIKE :acc_p"
        ),
        {"awc_p": awc_prefix, "acc": acc_id, "acc_p": acc_prefix},
    )
    await db.execute(
        text("DELETE FROM clinical_core.stock_orders WHERE scope_id = :blk OR scope_id LIKE :awc_p"),
        {"blk": blk_id, "awc_p": awc_prefix},
    )
    await db.execute(
        text("DELETE FROM clinical_core.stock_ledger WHERE scope_id = :blk OR scope_id LIKE :awc_p"),
        {"blk": blk_id, "awc_p": awc_prefix},
    )
    await db.execute(
        text(
            "DELETE FROM clinical_core.incentive_approvals "
            "WHERE block_id = :blk OR awc_id LIKE :awc_p OR worker_user_id LIKE :usr_p"
        ),
        {"blk": blk_id, "awc_p": awc_prefix, "usr_p": user_prefix},
    )
    await db.execute(
        text("DELETE FROM clinical_core.awc_daily_tracks WHERE awc_id LIKE :awc_p OR pseudonym_id LIKE :pid_p"),
        {"awc_p": awc_prefix, "pid_p": pid_prefix},
    )
    await db.execute(
        text("DELETE FROM clinical_core.awc_daily_status WHERE awc_id LIKE :awc_p"),
        {"awc_p": awc_prefix},
    )
    await db.execute(
        text("DELETE FROM clinical_core.block_triage_state WHERE block_id = :blk"),
        {"blk": blk_id},
    )
    await db.execute(
        text(
            "DELETE FROM clinical_core.household_members "
            "WHERE account_id = :acc OR account_id LIKE :acc_p OR pseudonym_id LIKE :pid_p"
        ),
        {"acc": acc_id, "acc_p": acc_prefix, "pid_p": pid_prefix},
    )

    # 6. PII Vault & Root Entities (beneficiaries, awc_directory, users)
    await db.execute(
        text(
            "DELETE FROM pii_vault.beneficiary_kyc_frs "
            "WHERE account_id = :acc OR account_id LIKE :acc_p OR pseudonym_id LIKE :pid_p"
        ),
        {"acc": acc_id, "acc_p": acc_prefix, "pid_p": pid_prefix},
    )
    await db.execute(
        text(
            "DELETE FROM pii_vault.authorized_nominees "
            "WHERE account_id = :acc OR account_id LIKE :acc_p OR pseudonym_id LIKE :pid_p"
        ),
        {"acc": acc_id, "acc_p": acc_prefix, "pid_p": pid_prefix},
    )
    await db.execute(
        delete(BeneficiaryAuthAccount).where(BeneficiaryAuthAccount.account_id.like(acc_prefix))
    )
    await db.execute(
        text("DELETE FROM pii_vault.consent_grants WHERE pseudonym_id LIKE :pid_p"),
        {"pid_p": pid_prefix},
    )
    await db.execute(
        text("DELETE FROM pii_vault.guardian_contacts WHERE pseudonym_id LIKE :pid_p"),
        {"pid_p": pid_prefix},
    )
    await db.execute(
        text("DELETE FROM pii_vault.beneficiary_pii WHERE pseudonym_id LIKE :pid_p"),
        {"pid_p": pid_prefix},
    )
    await db.execute(
        text("DELETE FROM clinical_core.beneficiaries WHERE pseudonym_id LIKE :pid_p"),
        {"pid_p": pid_prefix},
    )
    await db.execute(
        text("DELETE FROM clinical_core.awc_directory WHERE block_id = :blk"),
        {"blk": blk_id},
    )
    await db.execute(
        text("DELETE FROM clinical_core.auth_sessions WHERE user_id LIKE :usr_p"),
        {"usr_p": user_prefix},
    )
    await db.execute(
        text("DELETE FROM clinical_core.users WHERE user_id LIKE :usr_p"),
        {"usr_p": user_prefix},
    )


async def seed_single_sandbox(db: AsyncSession, idx: int) -> None:
    """Seed one isolated sandbox tenant SB{idx} with 7 users and rich domain records."""
    sb = f"SB{idx}"
    mpin = str(idx) * 4
    district_id = f"DIST-{sb}"
    block_id = f"BLK-{sb}"
    phc_id = f"PHC-{sb}"
    sector_id = f"SEC-{sb}"
    awcs = [
        (f"AWC-{sb}-001", f"Sandbox {idx} Centre 1", f"5900{idx}1"),
        (f"AWC-{sb}-002", f"Sandbox {idx} Centre 2", f"5900{idx}2"),
        (f"AWC-{sb}-003", f"Sandbox {idx} Centre 3", f"5900{idx}3"),
    ]
    awc1, lgd1 = awcs[0][0], awcs[0][2]
    awc2, lgd2 = awcs[1][0], awcs[1][2]
    awc3, lgd3 = awcs[2][0], awcs[2][2]

    now = get_now()
    today = now.date()

    await set_system_rls_context(db)
    await _cleanup_sandbox(db, sb)

    # 1. AWC directory (3 AWCs)
    for awc_id, awc_name, lgd in awcs:
        db.add(
            AwcDirectory(
                awc_id=awc_id,
                awc_name=awc_name,
                village_lgd_code=lgd,
                sector_id=sector_id,
                block_id=block_id,
                phc_id=phc_id,
                district_id=district_id,
                is_active=True,
                created_by=f"sb{idx}-cdpo",
                created_at=now,
                updated_at=now,
            )
        )
    await db.flush()

    # 2. 6 Staff Users + 1 Beneficiary Family Account
    mpin_hash, mpin_salt = hash_mpin(mpin)
    staff_specs: list[tuple[str, Role, str, str | None, str | None, str | None, str | None, str]] = [
        (f"sb{idx}-aww", Role.AWW, f"aww{idx}", awc1, lgd1, sector_id, None, f"910000{idx}001"),
        (f"sb{idx}-asha", Role.ASHA, f"asha{idx}", awc1, lgd1, sector_id, None, f"910000{idx}002"),
        (f"sb{idx}-sup", Role.SUPERVISOR, f"sup{idx}", None, None, sector_id, None, f"910000{idx}003"),
        (f"sb{idx}-doc", Role.PHC_MO, f"doc{idx}", None, None, None, phc_id, f"910000{idx}004"),
        (f"sb{idx}-cdpo", Role.CDPO, f"cdpo{idx}", None, None, None, None, f"910000{idx}005"),
        (f"sb{idx}-dpo", Role.DPO, f"dpo{idx}", None, None, None, None, f"910000{idx}006"),
    ]
    for uid, role, login_name, u_awc, u_lgd, u_sec, u_phc, mobile in staff_specs:
        db.add(
            User(
                user_id=uid,
                phone_or_login=login_name,
                mpin_hash=mpin_hash,
                mpin_salt=mpin_salt,
                role=role.value,
                awc_id=u_awc,
                village_lgd_code=u_lgd,
                sector_id=u_sec,
                block_id=None if role == Role.DPO else block_id,
                phc_id=u_phc,
                district_id=district_id,
                preferred_locale="en",
                is_active=True,
                full_name=f"{sb} {role.value.title()} Officer",
                mobile_phone=mobile,
                updated_at=now,
            )
        )

    fam_phone = f"910000{idx}007"
    fam_acc_id = f"ACC-{sb}-FAM"
    fam_hash, fam_salt = hash_mpin(mpin)
    db.add(
        BeneficiaryAuthAccount(
            account_id=fam_acc_id,
            phone_hmac=_hmac_phone(fam_phone),
            phone_enc=encrypt_pii(fam_phone),
            phone_last4=fam_phone[-4:],
            mpin_hash=fam_hash,
            mpin_salt=fam_salt,
            preferred_locale="en",
            sms_prefs_json={
                "complaint_updates": True,
                "ration_reminders": True,
                "vaccine_reminders": True,
                "checkup_reminders": True,
            },
            is_active=True,
            created_at=now,
            updated_at=now,
        )
    )
    await db.flush()

    created_accounts_by_phone: dict[str, str] = {fam_phone: fam_acc_id}
    pending_pii_and_contacts: list[tuple[str, str, str, str, date, str, str]] = []

    def _add_beneficiary(
        pid: str,
        ref: str,
        b_type: str,
        child_name: str,
        guardian_name: str,
        sex: str,
        dob: date,
        awc: str,
        lgd: str,
        *,
        phone: str = fam_phone,
        migration_status: str = "RESIDENT",
        school_going_flag: bool = False,
    ) -> None:
        db.add(
            Beneficiary(
                pseudonym_id=pid,
                source_child_ref=ref,
                awc_id=awc,
                village_lgd_code=lgd,
                sector_id=sector_id,
                block_id=block_id,
                district_id=district_id,
                sex=sex,
                dob=dob,
                migration_status=migration_status,
                school_going_flag=school_going_flag,
                beneficiary_type=b_type,
                status="ACTIVE",
            )
        )
        pending_pii_and_contacts.append((pid, b_type, child_name, guardian_name, dob, lgd, phone))

    async def _enqueue_pending_pii_and_contacts() -> None:
        while pending_pii_and_contacts:
            pid, b_type, child_name, guardian_name, dob, lgd, phone = pending_pii_and_contacts.pop(0)
            db.add(
                BeneficiaryPii(
                    pseudonym_id=pid,
                    child_name_enc=encrypt_pii(child_name).encode("utf-8"),
                    mother_name_enc=encrypt_pii(guardian_name).encode("utf-8"),
                    dob_enc=encrypt_pii(dob.isoformat()).encode("utf-8"),
                    village_lgd_code=lgd,
                    dob_year=dob.year,
                )
            )
            db.add(
                GuardianContact(
                    contact_id=f"GC-{pid}",
                    pseudonym_id=pid,
                    phone_enc=encrypt_pii(phone).encode("utf-8"),
                    phone_last4=phone[-4:],
                    preferred_locale="en",
                )
            )
            if phone != fam_phone:
                acc_for_phone = created_accounts_by_phone.get(phone)
                if acc_for_phone is None:
                    acc_for_phone = f"ACC-{sb}-{phone[-4:]}"
                    created_accounts_by_phone[phone] = acc_for_phone
                    acc_hash, acc_salt = hash_mpin(mpin)
                    db.add(
                        BeneficiaryAuthAccount(
                            account_id=acc_for_phone,
                            phone_hmac=_hmac_phone(phone),
                            phone_enc=encrypt_pii(phone),
                            phone_last4=phone[-4:],
                            mpin_hash=acc_hash,
                            mpin_salt=acc_salt,
                            preferred_locale="en",
                            sms_prefs_json={
                                "complaint_updates": True,
                                "ration_reminders": True,
                                "vaccine_reminders": True,
                                "checkup_reminders": True,
                            },
                            is_active=True,
                            created_at=now,
                            updated_at=now,
                        )
                    )
                    await db.flush()
                relation = (
                    "MOTHER"
                    if b_type in {"PREGNANT", "LACTATING"}
                    else "ADOLESCENT"
                    if b_type == "ADOLESCENT"
                    else "CHILD"
                )
                db.add(
                    HouseholdMember(
                        link_id=f"HM-{sb}-{pid}",
                        account_id=acc_for_phone,
                        pseudonym_id=pid,
                        relation=relation,
                        category=b_type,
                    )
                )

    # 3. Beneficiaries: Children across clinical states + Mother/Pregnant/Lactating/Adolescent + Splink pairs
    ch_norm = f"PS-{sb}-CHNORM"
    ch_36y = f"PS-{sb}-CH36Y"
    ch_inf = f"PS-{sb}-CHINF"
    ch_mam = f"PS-{sb}-CHMAM"
    ch_samu = f"PS-{sb}-CHSAMU"
    ch_samc = f"PS-{sb}-CHSAMC"
    ch_nrc = f"PS-{sb}-CHNRC"
    ch_cmam = f"PS-{sb}-CHCMAM"
    ch_pd60 = f"PS-{sb}-CHPD60"
    pw_norm = f"PS-{sb}-PWNORM"
    pw_hr = f"PS-{sb}-PWHR"
    lact_mom = f"PS-{sb}-LACT"
    adol_girl = f"PS-{sb}-ADOL"

    _add_beneficiary(ch_norm, f"{sb}-CH-NORM", "CHILD", f"Aarav {sb}", f"Meena {sb}", "M", today - timedelta(days=900), awc1, lgd1, phone=fam_phone)
    _add_beneficiary(ch_36y, f"{sb}-CH-36Y", "CHILD", f"Ishaan {sb}", f"Meena {sb}", "M", today - timedelta(days=1300), awc1, lgd1, phone=fam_phone)
    _add_beneficiary(ch_inf, f"{sb}-CH-INF", "CHILD", f"Tara {sb}", f"Rekha {sb}", "F", today - timedelta(days=120), awc1, lgd1, phone=f"910000{idx}112")
    _add_beneficiary(ch_mam, f"{sb}-CH-MAM", "CHILD", f"Kavya {sb}", f"Sunita {sb}", "F", today - timedelta(days=800), awc1, lgd1, phone=f"910000{idx}102")
    _add_beneficiary(ch_samu, f"{sb}-CH-SAMU", "CHILD", f"Rohan {sb}", f"Anita {sb}", "M", today - timedelta(days=700), awc2, lgd2, phone=f"910000{idx}103")
    _add_beneficiary(ch_samc, f"{sb}-CH-SAMC", "CHILD", f"Diya {sb}", f"Rekha {sb}", "F", today - timedelta(days=520), awc1, lgd1, phone=f"910000{idx}104")
    _add_beneficiary(ch_nrc, f"{sb}-CH-NRC", "CHILD", f"Vivaan {sb}", f"Pooja {sb}", "M", today - timedelta(days=610), awc2, lgd2, phone=f"910000{idx}105")
    _add_beneficiary(ch_cmam, f"{sb}-CH-CMAM", "CHILD", f"Ananya {sb}", f"Geeta {sb}", "F", today - timedelta(days=760), awc3, lgd3, phone=f"910000{idx}106")
    _add_beneficiary(ch_pd60, f"{sb}-CH-PD60", "CHILD", f"Kabir {sb}", f"Lata {sb}", "M", today - timedelta(days=840), awc1, lgd1, phone=f"910000{idx}107")
    _add_beneficiary(pw_norm, f"{sb}-PW-NORM", "PREGNANT", f"Savita {sb}", f"Ramesh {sb}", "F", date(1998, 4, 15), awc1, lgd1, phone=fam_phone)
    _add_beneficiary(pw_hr, f"{sb}-PW-HRANC", "PREGNANT", f"Radha {sb}", f"Suresh {sb}", "F", date(1997, 8, 20), awc1, lgd1, phone=f"910000{idx}109")
    _add_beneficiary(lact_mom, f"{sb}-LACT", "LACTATING", f"Priya {sb}", f"Mahesh {sb}", "F", date(1999, 2, 11), awc1, lgd1, phone=f"910000{idx}110")
    _add_beneficiary(adol_girl, f"{sb}-ADOL", "ADOLESCENT", f"Neha {sb}", f"Kiran {sb}", "F", date(2011, 6, 10), awc3, lgd3, phone=f"910000{idx}111", school_going_flag=True)
    await db.flush()

    await _enqueue_pending_pii_and_contacts()
    # Link fam{i} household directly to ch_norm, ch_36y (3-6y Daily Track), and pw_norm in AWC-SB{i}-001
    db.add(
        HouseholdMember(
            link_id=f"HM-{sb}-CH1",
            account_id=fam_acc_id,
            pseudonym_id=ch_norm,
            relation="CHILD",
            category="CHILD",
        )
    )
    db.add(
        HouseholdMember(
            link_id=f"HM-{sb}-CH2",
            account_id=fam_acc_id,
            pseudonym_id=ch_36y,
            relation="CHILD",
            category="CHILD",
        )
    )
    db.add(
        HouseholdMember(
            link_id=f"HM-{sb}-PW1",
            account_id=fam_acc_id,
            pseudonym_id=pw_norm,
            relation="MOTHER",
            category="PREGNANT",
        )
    )
    await db.flush()

    # 4. Measurements & Clinical Evaluations (including multi-point 60d/30d/today history on ch_mam & <6m infant)
    meas_specs = [
        (ch_norm, awc1, today - timedelta(days=1), 12.1, 88.0, 14.2, -0.3, [ClinicalFlag.NORMAL.value], CareLevel.ROUTINE_AWC.value, False, "STANDING"),
        (ch_36y, awc1, today - timedelta(days=1), 14.2, 97.0, 14.8, -0.4, [ClinicalFlag.NORMAL.value], CareLevel.ROUTINE_AWC.value, False, "STANDING"),
        (ch_inf, awc1, today - timedelta(days=1), 4.8, 58.0, None, -2.2, [ClinicalFlag.MAM.value], CareLevel.ROUTINE_AWC.value, False, "RECUMBENT"),
        (ch_mam, awc1, today - timedelta(days=60), 9.1, 81.0, 12.6, -1.6, [ClinicalFlag.NORMAL.value], CareLevel.ROUTINE_AWC.value, False, "STANDING"),
        (ch_mam, awc1, today - timedelta(days=30), 8.8, 81.5, 12.3, -2.0, [ClinicalFlag.MAM.value], CareLevel.ROUTINE_AWC.value, False, "STANDING"),
        (ch_mam, awc1, today, 8.6, 82.0, 12.1, -2.3, [ClinicalFlag.MAM.value], CareLevel.ROUTINE_AWC.value, False, "STANDING"),
        (ch_samu, awc2, today - timedelta(days=1), 7.1, 81.0, 11.2, -3.3, [ClinicalFlag.SAM_UNCOMPLICATED.value], CareLevel.SAM_UNCOMPLICATED_AWC_PHC.value, False, "STANDING"),
        (ch_samc, awc1, today - timedelta(days=1), 5.8, 76.0, 10.6, -4.1, [ClinicalFlag.SAM_COMPLICATED.value], CareLevel.EXPRESS_LANE_NRC.value, True, "RECUMBENT"),
        (ch_nrc, awc2, today - timedelta(days=1), 6.2, 78.0, 10.9, -3.7, [ClinicalFlag.SAM_COMPLICATED.value], CareLevel.EXPRESS_LANE_NRC.value, True, "RECUMBENT"),
        (ch_cmam, awc3, today - timedelta(days=1), 7.3, 82.0, 11.4, -3.1, [ClinicalFlag.SAM_UNCOMPLICATED.value], CareLevel.SAM_UNCOMPLICATED_AWC_PHC.value, False, "STANDING"),
        (ch_pd60, awc1, today - timedelta(days=1), 8.8, 84.0, 12.6, -2.1, [ClinicalFlag.MAM.value], CareLevel.ROUTINE_AWC.value, False, "STANDING"),
    ]
    for m_idx, (pid, awc, m_date, wt, ht, muac, whz, flags, care, exp_lane, posture) in enumerate(meas_specs, start=1):
        mid = f"MEAS-{sb}-{m_idx:02d}"
        db.add(
            MeasurementReadOnly(
                measurement_id=mid,
                pseudonym_id=pid,
                awc_id=awc,
                measurement_date=m_date,
                ingested_at=datetime.combine(m_date, now.time(), tzinfo=now.tzinfo) if m_date < today else now - timedelta(hours=6),
                weight_kg=wt,
                height_cm=ht,
                posture=posture,
                muac_cm=muac,
                oedema_grade="++" if pid == ch_samc else "NONE",
                feeding_difficulty_flag=(pid == ch_samc),
                whz=whz,
                waz=round(whz + 0.2, 2),
                haz=-1.0,
                baz=whz,
                quality_status="VALID",
                source="AWW_APP",
                recorded_by_user_id=f"sb{idx}-aww",
                recorded_by_role="AWW",
            )
        )
        await db.flush()
        db.add(
            ClinicalEvaluation(
                eval_id=f"EVAL-{sb}-{m_idx:02d}",
                measurement_id=mid,
                pseudonym_id=pid,
                tier1_flags_json=flags,
                care_level=care,
                danger_signs_json=["SEVERE_WASTING_OEDEMA"] if exp_lane else [],
                appetite_test_dose_g=30.0 if pid == ch_cmam else None,
                appetite_test_passed=True if pid == ch_cmam else None,
                requires_express_lane=exp_lane,
                evaluated_at=datetime.combine(m_date, now.time(), tzinfo=now.tzinfo) if m_date < today else now - timedelta(hours=5),
            )
        )
    await db.flush()

    # 5. Cases across Urgent / See Today / NRC / CMAM / 60-day Post-Discharge
    case_specs: list[dict[str, Any]] = [
        {
            "case_id": f"CASE-{sb}-EXURG",
            "pid": ch_samc,
            "awc": awc1,
            "lgd": lgd1,
            "status": CaseStatus.REFERRED.value,
            "flag": ClinicalFlag.SAM_COMPLICATED.value,
            "care": CareLevel.EXPRESS_LANE_NRC.value,
            "express": True,
            "owner_id": f"sb{idx}-doc",
            "owner_role": Role.PHC_MO.value,
            "sla": now + timedelta(hours=1, minutes=30),
            "esc": 0,
        },
        {
            "case_id": f"CASE-{sb}-SEETODAY",
            "pid": ch_samu,
            "awc": awc2,
            "lgd": lgd2,
            "status": CaseStatus.FLAGGED.value,
            "flag": ClinicalFlag.SAM_UNCOMPLICATED.value,
            "care": CareLevel.SAM_UNCOMPLICATED_AWC_PHC.value,
            "express": False,
            "owner_id": f"sb{idx}-sup",
            "owner_role": Role.SUPERVISOR.value,
            "sla": now + timedelta(hours=8),
            "esc": 0,
        },
        {
            "case_id": f"CASE-{sb}-MAM",
            "pid": ch_mam,
            "awc": awc1,
            "lgd": lgd1,
            "status": CaseStatus.FLAGGED.value,
            "flag": ClinicalFlag.MAM.value,
            "care": CareLevel.ROUTINE_AWC.value,
            "express": False,
            "owner_id": f"sb{idx}-aww",
            "owner_role": Role.AWW.value,
            "sla": now + timedelta(days=5),
            "esc": 0,
        },
        {
            "case_id": f"CASE-{sb}-NRC",
            "pid": ch_nrc,
            "awc": awc2,
            "lgd": lgd2,
            "status": CaseStatus.IN_NRC_CARE.value,
            "flag": ClinicalFlag.SAM_COMPLICATED.value,
            "care": CareLevel.EXPRESS_LANE_NRC.value,
            "express": True,
            "owner_id": f"sb{idx}-doc",
            "owner_role": Role.PHC_MO.value,
            "sla": now + timedelta(days=7),
            "esc": 0,
            "admission_wt": 6.2,
            "nrc_id": f"NRC-{sb}",
        },
        {
            "case_id": f"CASE-{sb}-CMAM",
            "pid": ch_cmam,
            "awc": awc3,
            "lgd": lgd3,
            "status": CaseStatus.IN_FOLLOWUP.value,
            "flag": ClinicalFlag.SAM_UNCOMPLICATED.value,
            "care": CareLevel.SAM_UNCOMPLICATED_AWC_PHC.value,
            "express": False,
            "owner_id": f"sb{idx}-doc",
            "owner_role": Role.PHC_MO.value,
            "sla": now + timedelta(days=14),
            "esc": 0,
            "acknowledged_at": now - timedelta(days=2),
        },
        {
            "case_id": f"CASE-{sb}-PD60",
            "pid": ch_pd60,
            "awc": awc1,
            "lgd": lgd1,
            "status": CaseStatus.POST_DISCHARGE_FOLLOWUP.value,
            "flag": ClinicalFlag.SAM_COMPLICATED.value,
            "care": CareLevel.EXPRESS_LANE_NRC.value,
            "express": False,
            "owner_id": f"sb{idx}-aww",
            "owner_role": Role.AWW.value,
            "sla": now + timedelta(days=15),
            "esc": 0,
            "admission_wt": 6.9,
            "discharge_wt": 8.4,
            "target_wt": 9.2,
        },
        {
            "case_id": f"CASE-{sb}-EWARN",
            "pid": ch_inf,
            "awc": awc1,
            "lgd": lgd1,
            "status": CaseStatus.IN_FOLLOWUP.value,
            "flag": ClinicalFlag.FALTERING_WEIGHT_2M.value,
            "care": CareLevel.AT_RISK_EARLY_WARNING.value,
            "express": False,
            "owner_id": f"sb{idx}-asha",
            "owner_role": Role.ASHA.value,
            "sla": now + timedelta(days=3),
            "esc": 0,
            "admission_wt": 4.1,
        },
    ]
    for cs in case_specs:
        db.add(
            CaseRecord(
                case_id=cs["case_id"],
                pseudonym_id=cs["pid"],
                awc_id=cs["awc"],
                village_lgd_code=cs["lgd"],
                sector_id=sector_id,
                block_id=block_id,
                phc_id=phc_id,
                status=cs["status"],
                tier1_primary_flag=cs["flag"],
                care_level=cs["care"],
                is_express_lane=cs["express"],
                is_overflow_queue=False,
                owner_user_id=cs["owner_id"],
                owner_role=cs["owner_role"],
                sla_due_at=cs["sla"],
                escalation_level=cs["esc"],
                acknowledged_at=cs.get("acknowledged_at"),
                admission_weight_kg=cs.get("admission_wt"),
                discharge_weight_kg=cs.get("discharge_wt"),
                target_weight_kg=cs.get("target_wt"),
                nrc_facility_id=cs.get("nrc_id"),
                created_at=now - timedelta(hours=2),
            )
        )
    await db.flush()

    for cs in case_specs:
        db.add(
            CaseEvent(
                event_id=f"CE-{cs['case_id']}-01",
                case_id=cs["case_id"],
                from_status=None,
                to_status=cs["status"],
                actor_id="sandbox-seeder",
                notes=f"Seeded {cs['status']} case for {sb}",
                created_at=now - timedelta(hours=2),
            )
        )

    for day_off in (7, 15, 30, 45, 60):
        db.add(
            PostDischargeTask(
                task_id=f"PDT-{sb}-D{day_off:02d}",
                case_id=f"CASE-{sb}-PD60",
                pseudonym_id=ch_pd60,
                awc_id=awc1,
                day_offset=day_off,
                due_at=now - timedelta(days=15 - day_off),
                status="COMPLETED" if day_off == 7 else "PENDING",
            )
        )
    await db.flush()

    # 6. Maternal Profiles (Normal + High-Risk ANC Hb 6.2 / BP 154/98 + Lactating) & Adolescent Assessment
    db.add(
        MaternalProfile(
            mother_pseudonym_id=pw_norm,
            awc_id=awc1,
            village_lgd_code=lgd1,
            lmp_date=today - timedelta(weeks=22),
            edd_date=today + timedelta(weeks=18),
            gestational_week=22,
            hb_g_dl=11.4,
            anc_weight_kg=54.0,
            ifa_compliant=True,
            last_bp_mmhg="118/76",
            hypertension_flag=False,
            status="PREGNANT",
            updated_at=now,
        )
    )
    db.add(
        MaternalProfile(
            mother_pseudonym_id=pw_hr,
            awc_id=awc1,
            village_lgd_code=lgd1,
            lmp_date=today - timedelta(weeks=28),
            edd_date=today + timedelta(weeks=12),
            gestational_week=28,
            hb_g_dl=6.2,
            anc_weight_kg=47.5,
            ifa_compliant=False,
            last_bp_mmhg="154/98",
            hypertension_flag=True,
            status="PREGNANT",
            updated_at=now,
        )
    )
    db.add(
        MaternalProfile(
            mother_pseudonym_id=lact_mom,
            awc_id=awc1,
            village_lgd_code=lgd1,
            gestational_week=None,
            hb_g_dl=10.8,
            anc_weight_kg=51.0,
            ifa_compliant=True,
            last_bp_mmhg="116/74",
            hypertension_flag=False,
            status="LACTATING",
            delivery_date=today - timedelta(days=35),
            updated_at=now,
        )
    )
    await db.flush()
    db.add(
        MaternalAncVisit(
            anc_visit_id=f"ANC-{sb}-HR01",
            mother_pseudonym_id=pw_hr,
            awc_id=awc1,
            visit_date=today,
            gestational_week=28,
            hb_g_dl=6.2,
            weight_kg=47.5,
            bp_mmhg="154/98",
            ifa_compliant=False,
            danger_signs_json=["SEVERE_HEADACHE", "BLURRED_VISION"],
            recorded_by=f"sb{idx}-asha",
            recorded_role="ASHA",
            created_at=now,
        )
    )
    db.add(
        AncIntervention(
            intervention_id=f"ANCI-{sb}-001",
            mother_pseudonym_id=pw_hr,
            awc_id=awc1,
            phc_id=phc_id,
            gestational_week=28,
            hb_g_dl=6.2,
            bp_mmhg="154/98",
            hypertension_flag=True,
            action="REFERRED_HIGH_RISK",
            clearance_status="REFERRED",
            note="High-risk severe anaemia & hypertension referral",
            created_at=now,
            updated_at=now,
        )
    )
    db.add(
        AdolescentAssessment(
            assessment_id=f"ADO-{sb}-001",
            pseudonym_id=adol_girl,
            awc_id=awc3,
            assessed_date=today,
            weight_kg=39.5,
            height_cm=148.0,
            bmi=18.03,
            hb_g_dl=11.2,
            ifa_tablets_given=4,
            school_going_flag=True,
            recorded_by=f"sb{idx}-aww",
            created_at=now,
        )
    )
    await db.flush()

    # 7. 2 Pending Splink Duplicate Pairs with match_reasons
    for p_idx in (1, 2):
        left_pid = f"PS-{sb}-DUP{p_idx}A"
        right_pid = f"PS-{sb}-DUP{p_idx}B"
        _add_beneficiary(
            left_pid,
            f"{sb}-DUP-{p_idx}A",
            "CHILD",
            f"Aarohi {sb} {p_idx}",
            f"Sunita {sb}",
            "F",
            today - timedelta(days=600),
            awc1,
            lgd1,
            phone=f"910000{idx}20{p_idx}",
        )
        _add_beneficiary(
            right_pid,
            f"{sb}-DUP-{p_idx}B",
            "CHILD",
            f"Aarohi {sb}{p_idx}",
            f"Sunita {sb}",
            "F",
            today - timedelta(days=598),
            awc2,
            lgd2,
            phone=f"910000{idx}20{p_idx}",
            migration_status="MIGRANT_IN",
        )
        await db.flush()
        await _enqueue_pending_pii_and_contacts()
        db.add(
            MeasurementReadOnly(
                measurement_id=f"MEAS-{sb}-DUP{p_idx}A",
                pseudonym_id=left_pid,
                awc_id=awc1,
                measurement_date=today - timedelta(days=10),
                ingested_at=now - timedelta(days=10),
                weight_kg=9.4,
                height_cm=78.0,
                posture="STANDING",
                quality_status="VALID",
                source="AWW_APP",
            )
        )
        db.add(
            SplinkReviewQueue(
                review_id=f"SPL-{sb}-{p_idx:03d}",
                left_pseudonym_id=left_pid,
                right_pseudonym_id=right_pid,
                match_probability=0.88 if p_idx == 1 else 0.81,
                comparison_payload_json={
                    "child_name_similarity": 0.94,
                    "mother_name_similarity": 0.96,
                    "same_phone_last4": True,
                    "dob_diff_days": 2,
                    "same_sector": True,
                    "left_awc_id": awc1,
                    "right_awc_id": awc2,
                    "match_reasons": [
                        "Mother name 96% match",
                        "Same phone last 4 digits",
                        "DOB within 2 days",
                        "Same sector",
                    ],
                },
                status="PENDING",
            )
        )

    # 8. Stock Items (RUTF, IFA, F75_F100, ORS_ZINC) + Open RUTF Order
    stock_levels = [
        ("RUTF", 14),
        ("IFA", 85),
        ("F75_F100", 6),
        ("ORS_ZINC", 40),
    ]
    for s_idx, (item_code, qty) in enumerate(stock_levels, start=1):
        db.add(
            StockLedgerEntry(
                entry_id=f"STK-{sb}-BLK-{s_idx:02d}",
                scope_type="BLOCK",
                scope_id=block_id,
                item_type=item_code,
                txn_type="COUNT",
                delta_units=qty,
                balance_after=qty,
                notes=f"Initial {sb} block stock",
                recorded_by=f"sb{idx}-cdpo",
                recorded_at=now - timedelta(hours=3),
            )
        )
        db.add(
            StockLedgerEntry(
                entry_id=f"STK-{sb}-AWC-{s_idx:02d}",
                scope_type="AWC",
                scope_id=awc1,
                item_type=item_code,
                txn_type="COUNT",
                delta_units=qty,
                balance_after=qty,
                notes=f"Initial {sb} AWC1 stock",
                recorded_by=f"sb{idx}-aww",
                recorded_at=now - timedelta(hours=3),
            )
        )
    db.add(
        StockOrder(
            order_id=f"ORD-{sb}-RUTF-01",
            scope_type="BLOCK",
            scope_id=block_id,
            item_type="RUTF",
            requested_qty=50,
            received_qty=0,
            status="ORDERED",
            ordered_by=f"sb{idx}-cdpo",
            notes=f"{sb} replenishment order",
            ordered_at=now - timedelta(hours=2),
        )
    )

    # 9. Grievances, Fraud Alert, Supervision Visit & CDPO Watch Action
    db.add(
        GrievanceTicket(
            ticket_id=f"GRV-{sb}-001",
            account_id=fam_acc_id,
            pseudonym_id=ch_norm,
            awc_id=awc1,
            sector_id=sector_id,
            category="THR_SHORTAGE",
            description=f"{sb} sample THR ration packet count discrepancy",
            sms_updates=True,
            status="OPEN",
            timeline_json=[{"event": "SUBMITTED", "at": now.isoformat(), "by": fam_acc_id}],
            created_at=now - timedelta(hours=4),
        )
    )
    db.add(
        HandoverAnticollusionAlert(
            alert_id=f"FRD-{sb}-001",
            handover_id=None,
            aww_user_id=f"sb{idx}-aww",
            pseudonym_id=ch_mam,
            awc_id=awc2,
            indicator_code="NO_QR_DEVICE_CLUSTER",
            severity="MEDIUM",
            details_json={"sandbox": sb, "count_30d": 5},
            status="OPEN",
            created_at=now - timedelta(hours=5),
        )
    )
    db.add(
        SupervisionVisit(
            visit_id=f"SUPV-{sb}-001",
            awc_id=awc2,
            sector_id=sector_id,
            block_id=block_id,
            inspector_user_id=f"sb{idx}-sup",
            inspector_role="SUPERVISOR",
            visited_at=now - timedelta(days=1),
            checklist_json={"weighing_scale_calibrated": True, "rutf_register_ok": False},
            score_pct=68,
            notes=f"{sb} routine supervisory visit",
            created_at=now - timedelta(days=1),
        )
    )
    db.add(
        CdpoWatchAction(
            action_id=f"WA-{sb}-001",
            block_id=block_id,
            awc_id=awc2,
            case_id=f"CASE-{sb}-SEETODAY",
            target_user_id=f"sb{idx}-sup",
            action_type="NUDGE_SUPERVISOR",
            reason=f"{sb} same-day SAM uncomplicated verification reminder",
            metadata_json={"sandbox": sb},
            actor_user_id=f"sb{idx}-cdpo",
            created_at=now - timedelta(hours=1),
        )
    )
    session_month = today.strftime("%Y-%m")
    vhsnd_specs = [
        (f"VHSND-{sb}-001", ch_norm, "IMMUNIZATION_DUE", "MR-1 / Penta due this VHSND", False),
        (f"VHSND-{sb}-002", ch_mam, "GROWTH_FOLLOWUP", "Monthly growth check & THR", False),
        (f"VHSND-{sb}-003", pw_norm, "ANC_CHECKUP", "2nd trimester ANC & IFA refill", False),
        (f"VHSND-{sb}-004", ch_pd60, "POST_DISCHARGE_REVIEW", "60-day NRC follow-up check", True),
    ]
    for v_id, v_pid, v_cat, v_det, v_mob in vhsnd_specs:
        db.add(
            VhsndMobilization(
                mobilization_id=v_id,
                session_month=session_month,
                awc_id=awc1,
                village_lgd_code=lgd1,
                pseudonym_id=v_pid,
                due_category=v_cat,
                due_detail=v_det,
                mobilized=v_mob,
                mobilized_by=f"sb{idx}-asha" if v_mob else None,
                mobilized_at=now - timedelta(hours=2) if v_mob else None,
            )
        )
    await db.flush()


async def _sandboxes_already_seeded(db: AsyncSession) -> bool:
    await set_system_rls_context(db)
    res = await db.execute(
        text(
            "SELECT COUNT(DISTINCT district_id) FROM clinical_core.awc_directory "
            "WHERE district_id IN ('DIST-SB1', 'DIST-SB2', 'DIST-SB3', 'DIST-SB4')"
        )
    )
    return int(res.scalar_one() or 0) == 4


async def seed_all_sandboxes(*, reset: bool = False) -> list[SandboxCredential]:
    async with AsyncSessionLocal() as db:
        if not reset and await _sandboxes_already_seeded(db):
            print("Sandboxes SB1-SB4 already seeded (use --reset to wipe & re-seed)")
            return build_sandbox_credentials()
        for idx in range(1, 5):
            await seed_single_sandbox(db, idx)
        await db.commit()
    return build_sandbox_credentials()


def format_credentials_table(creds: list[SandboxCredential]) -> str:
    header = (
        f"{'SB':<4} {'Role':<12} {'Username':<8} {'Mobile':<12} {'MPIN':<5} "
        f"{'District':<9} {'Block':<8} {'PHC':<8} {'Sector':<8} {'AWC':<11}"
    )
    lines = [header, "-" * len(header)]
    for c in creds:
        lines.append(
            f"{c.sandbox:<4} {c.role:<12} {c.username:<8} {c.mobile:<12} {c.mpin:<5} "
            f"{c.district_id:<9} {c.block_id:<8} {c.phc_id:<8} {c.sector_id:<8} {(c.awc_id or '-'):<11}"
        )
    return "\n".join(lines)


async def _main(*, reset: bool = False) -> None:
    creds = await seed_all_sandboxes(reset=reset)
    print(format_credentials_table(creds))
    await engine.dispose()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Seed isolated 4x7 PoshanSetu sandboxes (SB1-SB4).")
    parser.add_argument(
        "--reset",
        action="store_true",
        help="Wipe existing SB1-SB4 sandbox records and re-seed from scratch.",
    )
    args = parser.parse_args()
    asyncio.run(_main(reset=args.reset))
