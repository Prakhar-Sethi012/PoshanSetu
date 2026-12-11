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
from app.cdpo.models import AwcDirectory, CdpoWatchAction, IncentiveApproval  # noqa: E402
from app.clinical.models import (  # noqa: E402
    AncIntervention,
    ClinicalEvaluation,
    MaternalAncVisit,
    MaternalProfile,
)
from app.handovers.models import HandoverAnticollusionAlert  # noqa: E402
from app.identity.crypto import encrypt_pii  # noqa: E402
from app.ml_ranker.models import MlRiskScore  # noqa: E402
from app.identity.models import (  # noqa: E402
    Beneficiary,
    BeneficiaryPii,
    ConsentGrant,
    GuardianContact,
    SplinkReviewQueue,
)
from app.oversight.models import SupervisionVisit  # noqa: E402
from app.quality.centre_analytics import compute_awc_quality_scores  # noqa: E402
from app.quality.models import AwcQualityScore, QualityFlag  # noqa: E402
from app.shared.auth_stub import set_system_rls_context  # noqa: E402
from app.shared.clock import get_now  # noqa: E402
from app.shared.db import AsyncSessionLocal, engine  # noqa: E402
from app.shared.enums import BivRootCause, CareLevel, CaseStatus, ClinicalFlag, QualityStatus, Role  # noqa: E402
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
        text("DELETE FROM clinical_core.awc_quality_scores WHERE awc_id LIKE :awc_p"),
        {"awc_p": awc_prefix},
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
    ch_samc2 = f"PS-{sb}-CHSAMC2"
    ch_nrc = f"PS-{sb}-CHNRC"
    ch_nrc2 = f"PS-{sb}-CHNRC2"
    ch_cmam = f"PS-{sb}-CHCMAM"
    ch_cmam2 = f"PS-{sb}-CHCMAM2"
    ch_pd60 = f"PS-{sb}-CHPD60"
    ch_pd60_2 = f"PS-{sb}-CHPD602"
    pw_norm = f"PS-{sb}-PWNORM"
    pw_hr = f"PS-{sb}-PWHR"
    pw_hr2 = f"PS-{sb}-PWHR2"
    lact_mom = f"PS-{sb}-LACT"
    adol_girl = f"PS-{sb}-ADOL"

    _add_beneficiary(ch_norm, f"{sb}-CH-NORM", "CHILD", f"Aarav {sb}", f"Meena {sb}", "M", today - timedelta(days=900), awc1, lgd1, phone=fam_phone)
    _add_beneficiary(ch_36y, f"{sb}-CH-36Y", "CHILD", f"Ishaan {sb}", f"Meena {sb}", "M", today - timedelta(days=1300), awc1, lgd1, phone=fam_phone)
    _add_beneficiary(ch_inf, f"{sb}-CH-INF", "CHILD", f"Tara {sb}", f"Rekha {sb}", "F", today - timedelta(days=120), awc1, lgd1, phone=f"910000{idx}112")
    _add_beneficiary(ch_mam, f"{sb}-CH-MAM", "CHILD", f"Kavya {sb}", f"Sunita {sb}", "F", today - timedelta(days=800), awc1, lgd1, phone=f"910000{idx}102")
    _add_beneficiary(ch_samu, f"{sb}-CH-SAMU", "CHILD", f"Rohan {sb}", f"Anita {sb}", "M", today - timedelta(days=700), awc2, lgd2, phone=f"910000{idx}103")
    _add_beneficiary(ch_samc, f"{sb}-CH-SAMC", "CHILD", f"Diya {sb}", f"Rekha {sb}", "F", today - timedelta(days=520), awc1, lgd1, phone=f"910000{idx}104")
    _add_beneficiary(ch_samc2, f"{sb}-CH-SAMC2", "CHILD", f"Saanvi {sb}", f"Pooja {sb}", "F", today - timedelta(days=640), awc1, lgd1, phone=f"910000{idx}113")
    _add_beneficiary(ch_nrc, f"{sb}-CH-NRC", "CHILD", f"Vivaan {sb}", f"Pooja {sb}", "M", today - timedelta(days=610), awc2, lgd2, phone=f"910000{idx}105")
    _add_beneficiary(ch_nrc2, f"{sb}-CH-NRC2", "CHILD", f"Arjun {sb}", f"Nandini {sb}", "M", today - timedelta(days=720), awc1, lgd1, phone=f"910000{idx}114")
    _add_beneficiary(ch_cmam, f"{sb}-CH-CMAM", "CHILD", f"Ananya {sb}", f"Geeta {sb}", "F", today - timedelta(days=760), awc3, lgd3, phone=f"910000{idx}106")
    _add_beneficiary(ch_cmam2, f"{sb}-CH-CMAM2", "CHILD", f"Reyansh {sb}", f"Sharda {sb}", "M", today - timedelta(days=740), awc3, lgd3, phone=f"910000{idx}117")
    _add_beneficiary(ch_pd60, f"{sb}-CH-PD60", "CHILD", f"Kabir {sb}", f"Lata {sb}", "M", today - timedelta(days=840), awc1, lgd1, phone=f"910000{idx}107")
    _add_beneficiary(ch_pd60_2, f"{sb}-CH-PD602", "CHILD", f"Meera {sb}", f"Komal {sb}", "F", today - timedelta(days=900), awc2, lgd2, phone=f"910000{idx}115")
    _add_beneficiary(pw_norm, f"{sb}-PW-NORM", "PREGNANT", f"Savita {sb}", f"Ramesh {sb}", "F", date(1998, 4, 15), awc1, lgd1, phone=fam_phone)
    _add_beneficiary(pw_hr, f"{sb}-PW-HRANC", "PREGNANT", f"Radha {sb}", f"Suresh {sb}", "F", date(1997, 8, 20), awc1, lgd1, phone=f"910000{idx}109")
    _add_beneficiary(pw_hr2, f"{sb}-PW-HRANC2", "PREGNANT", f"Lakshmi {sb}", f"Mohan {sb}", "F", date(1996, 11, 5), awc2, lgd2, phone=f"910000{idx}116")
    _add_beneficiary(lact_mom, f"{sb}-LACT", "LACTATING", f"Priya {sb}", f"Mahesh {sb}", "F", date(1999, 2, 11), awc1, lgd1, phone=f"910000{idx}110")
    _add_beneficiary(adol_girl, f"{sb}-ADOL", "ADOLESCENT", f"Neha {sb}", f"Kiran {sb}", "F", date(2011, 6, 10), awc3, lgd3, phone=f"910000{idx}111", school_going_flag=True)
    await db.flush()

    await _enqueue_pending_pii_and_contacts()
    await db.flush()

    # Active DPDP PHC referral consent for Doctor-viewable patients (ch_samc intentionally left unconsented)
    for c_pid in (ch_samc2, ch_nrc, ch_nrc2, ch_cmam, ch_cmam2, ch_samu, ch_pd60, ch_pd60_2, ch_mam, ch_inf, pw_hr, pw_hr2):
        db.add(
            ConsentGrant(
                consent_id=f"CNS-{c_pid}",
                pseudonym_id=c_pid,
                phc_referral_sharing=True,
                abdm_record_sync=False,
                sms_notifications=True,
                channel="OTP",
                aww_user_id=f"sb{idx}-aww",
                notice_version="v1",
                locale="en",
                status="ACTIVE",
                granted_at=now - timedelta(days=5),
                retention_expires_at=now + timedelta(days=365),
            )
        )
    await db.flush()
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

    # 4. Measurements & Clinical Evaluations (multi-centre quality differentiation + longitudinal history)
    meas_specs: list[tuple[Any, ...]] = [
        (ch_norm, awc1, today - timedelta(days=1), 12.1, 88.0, 14.2, -0.3, [ClinicalFlag.NORMAL.value], CareLevel.ROUTINE_AWC.value, False, "STANDING", QualityStatus.VALID.value, None),
        (ch_36y, awc1, today - timedelta(days=1), 14.2, 97.0, 14.8, -0.4, [ClinicalFlag.NORMAL.value], CareLevel.ROUTINE_AWC.value, False, "STANDING", QualityStatus.VALID.value, None),
        (ch_inf, awc1, today - timedelta(days=1), 4.8, 58.0, None, -2.2, [ClinicalFlag.MAM.value], CareLevel.ROUTINE_AWC.value, False, "RECUMBENT", QualityStatus.VALID.value, None),
        (ch_mam, awc1, today - timedelta(days=60), 9.1, 81.0, 12.6, -1.6, [ClinicalFlag.NORMAL.value], CareLevel.ROUTINE_AWC.value, False, "STANDING", QualityStatus.VALID.value, None),
        (ch_mam, awc1, today - timedelta(days=30), 8.8, 81.5, 12.3, -2.0, [ClinicalFlag.MAM.value], CareLevel.ROUTINE_AWC.value, False, "STANDING", QualityStatus.VALID.value, None),
        (ch_mam, awc1, today, 8.6, 82.0, 12.1, -2.3, [ClinicalFlag.MAM.value], CareLevel.ROUTINE_AWC.value, False, "STANDING", QualityStatus.VALID.value, None),
        (ch_samu, awc2, today - timedelta(days=1), 7.1, 81.0, 11.2, -3.3, [ClinicalFlag.SAM_UNCOMPLICATED.value], CareLevel.SAM_UNCOMPLICATED_AWC_PHC.value, False, "STANDING", QualityStatus.VALID.value, None),
        (ch_samc, awc1, today - timedelta(days=1), 5.8, 76.0, 10.6, -4.1, [ClinicalFlag.SAM_COMPLICATED.value], CareLevel.EXPRESS_LANE_NRC.value, True, "RECUMBENT", QualityStatus.VALID.value, None),
        (ch_samc2, awc1, today - timedelta(days=1), 6.1, 77.2, 10.8, -3.8, [ClinicalFlag.SAM_COMPLICATED.value], CareLevel.EXPRESS_LANE_NRC.value, True, "RECUMBENT", QualityStatus.VALID.value, None),
        (ch_nrc, awc2, today - timedelta(days=1), 6.2, 78.0, 10.9, -3.7, [ClinicalFlag.SAM_COMPLICATED.value], CareLevel.EXPRESS_LANE_NRC.value, True, "RECUMBENT", QualityStatus.VALID.value, None),
        (ch_nrc2, awc1, today - timedelta(days=6), 6.1, 79.1, 10.8, -3.7, [ClinicalFlag.SAM_COMPLICATED.value], CareLevel.EXPRESS_LANE_NRC.value, False, "STANDING", QualityStatus.VALID.value, None),
        (ch_nrc2, awc1, today - timedelta(days=3), 6.3, 79.2, 10.9, -3.5, [ClinicalFlag.SAM_COMPLICATED.value], CareLevel.EXPRESS_LANE_NRC.value, False, "STANDING", QualityStatus.VALID.value, None),
        (ch_nrc2, awc1, today - timedelta(days=1), 6.6, 79.3, 11.1, -3.3, [ClinicalFlag.SAM_COMPLICATED.value], CareLevel.EXPRESS_LANE_NRC.value, False, "STANDING", QualityStatus.VALID.value, None),
        (ch_cmam, awc3, today - timedelta(days=1), 7.3, 82.0, 11.4, -3.1, [ClinicalFlag.SAM_UNCOMPLICATED.value], CareLevel.SAM_UNCOMPLICATED_AWC_PHC.value, False, "STANDING", QualityStatus.VALID.value, None),
        (ch_cmam2, awc3, today - timedelta(days=14), 6.8, 80.1, 11.2, -3.0, [ClinicalFlag.SAM_UNCOMPLICATED.value], CareLevel.SAM_UNCOMPLICATED_AWC_PHC.value, False, "STANDING", QualityStatus.VALID.value, None),
        (ch_cmam2, awc3, today - timedelta(days=7), 7.1, 80.3, 11.3, -2.9, [ClinicalFlag.SAM_UNCOMPLICATED.value], CareLevel.SAM_UNCOMPLICATED_AWC_PHC.value, False, "STANDING", QualityStatus.VALID.value, None),
        (ch_cmam2, awc3, today - timedelta(days=1), 7.4, 80.6, 11.4, -2.8, [ClinicalFlag.SAM_UNCOMPLICATED.value], CareLevel.SAM_UNCOMPLICATED_AWC_PHC.value, False, "STANDING", QualityStatus.VALID.value, None),
        (ch_pd60, awc1, today - timedelta(days=1), 8.8, 84.0, 12.6, -2.1, [ClinicalFlag.MAM.value], CareLevel.ROUTINE_AWC.value, False, "STANDING", QualityStatus.VALID.value, None),
        (ch_pd60_2, awc2, today - timedelta(days=14), 8.0, 82.2, 12.1, -2.2, [ClinicalFlag.MAM.value], CareLevel.ROUTINE_AWC.value, False, "STANDING", QualityStatus.VALID.value, None),
        (ch_pd60_2, awc2, today - timedelta(days=1), 8.5, 82.4, 12.4, -1.9, [ClinicalFlag.MAM.value], CareLevel.ROUTINE_AWC.value, False, "STANDING", QualityStatus.VALID.value, None),
        # AWC-1 Good centre (~95): clean non-rounded decimals + 1 BIV outlier
        (ch_norm, awc1, today - timedelta(days=12), 11.4, 87.2, 14.1, -0.5, [ClinicalFlag.NORMAL.value], CareLevel.ROUTINE_AWC.value, False, "STANDING", QualityStatus.VALID.value, None),
        (ch_norm, awc1, today - timedelta(days=24), 11.8, 87.6, 14.1, -0.4, [ClinicalFlag.NORMAL.value], CareLevel.ROUTINE_AWC.value, False, "STANDING", QualityStatus.VALID.value, None),
        (ch_norm, awc1, today - timedelta(days=42), 11.7, 188.0, 14.1, None, [ClinicalFlag.NORMAL.value], CareLevel.ROUTINE_AWC.value, False, "STANDING", QualityStatus.FLAGGED_BIV.value, BivRootCause.SUSPECT_HEIGHT.value),
        (ch_norm, awc1, today - timedelta(days=56), 11.2, 86.4, 14.0, -0.6, [ClinicalFlag.NORMAL.value], CareLevel.ROUTINE_AWC.value, False, "STANDING", QualityStatus.VALID.value, None),
        (ch_36y, awc1, today - timedelta(days=18), 13.9, 96.4, 14.7, -0.5, [ClinicalFlag.NORMAL.value], CareLevel.ROUTINE_AWC.value, False, "STANDING", QualityStatus.VALID.value, None),
        (ch_36y, awc1, today - timedelta(days=48), 13.6, 95.8, 14.6, None, [ClinicalFlag.NORMAL.value], CareLevel.ROUTINE_AWC.value, False, "STANDING", QualityStatus.VALID.value, None),
        (ch_36y, awc1, today - timedelta(days=74), 13.4, 95.1, 14.6, None, [ClinicalFlag.NORMAL.value], CareLevel.ROUTINE_AWC.value, False, "STANDING", QualityStatus.VALID.value, None),
        (ch_pd60, awc1, today - timedelta(days=21), 8.4, 83.2, 12.4, -2.2, [ClinicalFlag.MAM.value], CareLevel.ROUTINE_AWC.value, False, "STANDING", QualityStatus.VALID.value, None),
        (ch_pd60, awc1, today - timedelta(days=68), 7.8, 82.6, 12.2, -2.4, [ClinicalFlag.MAM.value], CareLevel.ROUTINE_AWC.value, False, "STANDING", QualityStatus.VALID.value, None),
        (ch_pd60, awc1, today - timedelta(days=82), 6.3, 81.9, 11.8, -2.9, [ClinicalFlag.MAM.value], CareLevel.ROUTINE_AWC.value, False, "STANDING", QualityStatus.VALID.value, None),
        # AWC-2 Weak centre (~61): >50% .0/.5 digit heaping + 2 FLAGGED_BIV + 1 copy-paste pair
        (ch_samu, awc2, today - timedelta(days=7), 7.0, 81.2, 11.2, -3.1, [ClinicalFlag.SAM_UNCOMPLICATED.value], CareLevel.SAM_UNCOMPLICATED_AWC_PHC.value, False, "STANDING", QualityStatus.VALID.value, None),
        (ch_samu, awc2, today - timedelta(days=14), 7.5, 81.4, 11.2, -2.9, [ClinicalFlag.SAM_UNCOMPLICATED.value], CareLevel.SAM_UNCOMPLICATED_AWC_PHC.value, False, "STANDING", QualityStatus.VALID.value, None),
        (ch_samu, awc2, today - timedelta(days=18), 7.0, 81.0, 11.1, -3.1, [ClinicalFlag.SAM_UNCOMPLICATED.value], CareLevel.SAM_UNCOMPLICATED_AWC_PHC.value, False, "STANDING", QualityStatus.VALID.value, None),
        (ch_samu, awc2, today - timedelta(days=32), 7.0, 81.0, 11.1, None, [ClinicalFlag.SAM_UNCOMPLICATED.value], CareLevel.SAM_UNCOMPLICATED_AWC_PHC.value, False, "STANDING", QualityStatus.VALID.value, None),
        (ch_samu, awc2, today - timedelta(days=44), 6.5, 80.6, 11.0, None, [ClinicalFlag.SAM_UNCOMPLICATED.value], CareLevel.SAM_UNCOMPLICATED_AWC_PHC.value, False, "STANDING", QualityStatus.VALID.value, None),
        (ch_samu, awc2, today - timedelta(days=58), 7.2, 80.2, 11.0, None, [ClinicalFlag.SAM_UNCOMPLICATED.value], CareLevel.SAM_UNCOMPLICATED_AWC_PHC.value, False, "STANDING", QualityStatus.VALID.value, None),
        (ch_samu, awc2, today - timedelta(days=72), 21.0, 80.0, 11.0, None, [ClinicalFlag.SAM_UNCOMPLICATED.value], CareLevel.SAM_UNCOMPLICATED_AWC_PHC.value, False, "STANDING", QualityStatus.FLAGGED_BIV.value, BivRootCause.SUSPECT_WEIGHT.value),
        (ch_samu, awc2, today - timedelta(days=84), 6.4, 79.8, 10.9, None, [ClinicalFlag.SAM_UNCOMPLICATED.value], CareLevel.SAM_UNCOMPLICATED_AWC_PHC.value, False, "STANDING", QualityStatus.VALID.value, None),
        (ch_nrc, awc2, today - timedelta(days=9), 6.5, 78.2, 10.9, -3.5, [ClinicalFlag.SAM_COMPLICATED.value], CareLevel.EXPRESS_LANE_NRC.value, True, "RECUMBENT", QualityStatus.VALID.value, None),
        (ch_nrc, awc2, today - timedelta(days=20), 6.0, 77.9, 10.8, -3.6, [ClinicalFlag.SAM_COMPLICATED.value], CareLevel.EXPRESS_LANE_NRC.value, True, "RECUMBENT", QualityStatus.VALID.value, None),
        (ch_nrc, awc2, today - timedelta(days=36), 6.3, 77.6, 10.8, None, [ClinicalFlag.SAM_COMPLICATED.value], CareLevel.EXPRESS_LANE_NRC.value, True, "RECUMBENT", QualityStatus.VALID.value, None),
        (ch_nrc, awc2, today - timedelta(days=49), 6.5, 77.3, 10.7, None, [ClinicalFlag.SAM_COMPLICATED.value], CareLevel.EXPRESS_LANE_NRC.value, True, "RECUMBENT", QualityStatus.VALID.value, None),
        (ch_nrc, awc2, today - timedelta(days=63), 1.8, 77.1, 10.7, None, [ClinicalFlag.SAM_COMPLICATED.value], CareLevel.EXPRESS_LANE_NRC.value, True, "RECUMBENT", QualityStatus.FLAGGED_BIV.value, BivRootCause.SUSPECT_WEIGHT.value),
        (ch_nrc, awc2, today - timedelta(days=78), 6.1, 76.9, 10.6, None, [ClinicalFlag.SAM_COMPLICATED.value], CareLevel.EXPRESS_LANE_NRC.value, True, "RECUMBENT", QualityStatus.VALID.value, None),
        # AWC-3 Moderate / Scale Drift (~74): 1 FLAGGED_BIV + 30d WHZ shift vs baseline triggers scale_drift_alert
        (ch_cmam, awc3, today - timedelta(days=3), 7.2, 81.9, 11.4, -3.0, [ClinicalFlag.SAM_UNCOMPLICATED.value], CareLevel.SAM_UNCOMPLICATED_AWC_PHC.value, False, "STANDING", QualityStatus.VALID.value, None),
        (ch_cmam, awc3, today - timedelta(days=7), 7.4, 81.8, 11.4, -2.9, [ClinicalFlag.SAM_UNCOMPLICATED.value], CareLevel.SAM_UNCOMPLICATED_AWC_PHC.value, False, "STANDING", QualityStatus.VALID.value, None),
        (ch_cmam, awc3, today - timedelta(days=12), 7.1, 81.7, 11.5, -2.9, [ClinicalFlag.SAM_UNCOMPLICATED.value], CareLevel.SAM_UNCOMPLICATED_AWC_PHC.value, False, "STANDING", QualityStatus.VALID.value, None),
        (ch_cmam, awc3, today - timedelta(days=17), 7.6, 81.6, 11.5, -2.8, [ClinicalFlag.SAM_UNCOMPLICATED.value], CareLevel.SAM_UNCOMPLICATED_AWC_PHC.value, False, "STANDING", QualityStatus.VALID.value, None),
        (ch_cmam, awc3, today - timedelta(days=19), 19.8, 44.0, 11.5, None, [ClinicalFlag.SAM_UNCOMPLICATED.value], CareLevel.SAM_UNCOMPLICATED_AWC_PHC.value, False, "STANDING", QualityStatus.FLAGGED_BIV.value, BivRootCause.SUSPECT_WEIGHT.value),
        (ch_cmam, awc3, today - timedelta(days=23), 7.7, 81.5, 11.6, -2.9, [ClinicalFlag.SAM_UNCOMPLICATED.value], CareLevel.SAM_UNCOMPLICATED_AWC_PHC.value, False, "STANDING", QualityStatus.VALID.value, None),
        (ch_cmam, awc3, today - timedelta(days=35), 7.8, 81.4, 11.7, -1.1, [ClinicalFlag.MAM.value], CareLevel.ROUTINE_AWC.value, False, "STANDING", QualityStatus.VALID.value, None),
        (ch_cmam, awc3, today - timedelta(days=40), 7.9, 81.3, 11.7, -1.1, [ClinicalFlag.MAM.value], CareLevel.ROUTINE_AWC.value, False, "STANDING", QualityStatus.VALID.value, None),
        (ch_cmam, awc3, today - timedelta(days=46), 8.1, 81.2, 11.8, -1.1, [ClinicalFlag.MAM.value], CareLevel.ROUTINE_AWC.value, False, "STANDING", QualityStatus.VALID.value, None),
        (ch_cmam, awc3, today - timedelta(days=52), 8.2, 81.1, 11.8, -1.1, [ClinicalFlag.MAM.value], CareLevel.ROUTINE_AWC.value, False, "STANDING", QualityStatus.VALID.value, None),
        (ch_cmam, awc3, today - timedelta(days=58), 8.3, 81.0, 11.9, -1.1, [ClinicalFlag.MAM.value], CareLevel.ROUTINE_AWC.value, False, "STANDING", QualityStatus.VALID.value, None),
        (ch_cmam, awc3, today - timedelta(days=64), 8.4, 80.9, 11.9, -1.1, [ClinicalFlag.MAM.value], CareLevel.ROUTINE_AWC.value, False, "STANDING", QualityStatus.VALID.value, None),
        (ch_cmam, awc3, today - timedelta(days=70), 8.6, 80.8, 12.0, -1.1, [ClinicalFlag.MAM.value], CareLevel.ROUTINE_AWC.value, False, "STANDING", QualityStatus.VALID.value, None),
        (ch_cmam, awc3, today - timedelta(days=75), 8.7, 80.7, 12.0, -1.1, [ClinicalFlag.MAM.value], CareLevel.ROUTINE_AWC.value, False, "STANDING", QualityStatus.VALID.value, None),
        (ch_cmam, awc3, today - timedelta(days=80), 8.8, 80.6, 12.1, -1.1, [ClinicalFlag.MAM.value], CareLevel.ROUTINE_AWC.value, False, "STANDING", QualityStatus.VALID.value, None),
        (ch_cmam, awc3, today - timedelta(days=84), 8.9, 80.5, 12.1, -1.1, [ClinicalFlag.MAM.value], CareLevel.ROUTINE_AWC.value, False, "STANDING", QualityStatus.VALID.value, None),
        (ch_cmam, awc3, today - timedelta(days=88), 9.1, 80.4, 12.2, -1.1, [ClinicalFlag.MAM.value], CareLevel.ROUTINE_AWC.value, False, "STANDING", QualityStatus.VALID.value, None),
    ]
    seeded_measurements: list[dict[str, Any]] = []
    for m_idx, (pid, awc, m_date, wt, ht, muac, whz, flags, care, exp_lane, posture, q_status, biv_cause) in enumerate(meas_specs, start=1):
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
                waz=round(whz + 0.2, 2) if whz is not None else None,
                haz=-1.0 if whz is not None else None,
                baz=whz,
                quality_status=q_status,
                source="AWW_APP",
                recorded_by_user_id=f"sb{idx}-aww",
                recorded_by_role="AWW",
            )
        )
        seeded_measurements.append(
            {
                "awc_id": awc,
                "pseudonym_id": pid,
                "measurement_date": m_date,
                "weight_kg": wt,
                "height_cm": ht,
                "whz": whz,
                "quality_status": q_status,
            }
        )
        await db.flush()
        if biv_cause is not None:
            db.add(
                QualityFlag(
                    flag_id=f"QF-{sb}-{m_idx:02d}",
                    measurement_id=mid,
                    validation_error_codes_json=[biv_cause],
                    biv_root_cause=biv_cause,
                )
            )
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
            "created_at": now - timedelta(hours=2),
            "sla": now + timedelta(hours=1, minutes=30),
            "esc": 0,
        },
        {
            "case_id": f"CASE-{sb}-EXURG2",
            "pid": ch_samc2,
            "awc": awc1,
            "lgd": lgd1,
            "status": CaseStatus.REFERRED.value,
            "flag": ClinicalFlag.SAM_COMPLICATED.value,
            "care": CareLevel.EXPRESS_LANE_NRC.value,
            "express": True,
            "owner_id": f"sb{idx}-doc",
            "owner_role": Role.PHC_MO.value,
            "created_at": now - timedelta(hours=1, minutes=30),
            "sla": now + timedelta(hours=1, minutes=45),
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
            "created_at": now - timedelta(hours=10),
            "sla": now - timedelta(hours=2),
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
            "created_at": now - timedelta(days=1),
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
            "express": False,
            "owner_id": f"sb{idx}-doc",
            "owner_role": Role.PHC_MO.value,
            "created_at": now - timedelta(days=3),
            "sla": now - timedelta(days=2),
            "acknowledged_at": now - timedelta(days=3) + timedelta(hours=4),
            "arrival_verified_at": now - timedelta(days=2),
            "nrc_admission_date": (now - timedelta(days=2)).date(),
            "esc": 0,
            "admission_wt": 6.2,
            "nrc_id": f"NRC-{sb}",
        },
        {
            "case_id": f"CASE-{sb}-NRC2",
            "pid": ch_nrc2,
            "awc": awc1,
            "lgd": lgd1,
            "status": CaseStatus.IN_NRC_CARE.value,
            "flag": ClinicalFlag.SAM_COMPLICATED.value,
            "care": CareLevel.EXPRESS_LANE_NRC.value,
            "express": False,
            "owner_id": f"sb{idx}-doc",
            "owner_role": Role.PHC_MO.value,
            "created_at": now - timedelta(days=6),
            "sla": now + timedelta(days=7),
            "acknowledged_at": now - timedelta(days=6) + timedelta(hours=3, minutes=30),
            "arrival_verified_at": now - timedelta(days=6),
            "nrc_admission_date": (now - timedelta(days=6)).date(),
            "esc": 0,
            "admission_wt": 6.0,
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
            "created_at": now - timedelta(days=5),
            "sla": now + timedelta(days=14),
            "esc": 0,
            "acknowledged_at": now - timedelta(days=5) + timedelta(hours=3, minutes=30),
        },
        {
            "case_id": f"CASE-{sb}-CMAM2",
            "pid": ch_cmam2,
            "awc": awc3,
            "lgd": lgd3,
            "status": CaseStatus.IN_FOLLOWUP.value,
            "flag": ClinicalFlag.SAM_UNCOMPLICATED.value,
            "care": CareLevel.SAM_UNCOMPLICATED_AWC_PHC.value,
            "express": False,
            "owner_id": f"sb{idx}-doc",
            "owner_role": Role.PHC_MO.value,
            "created_at": now - timedelta(days=14),
            "sla": now + timedelta(days=10),
            "esc": 0,
            "acknowledged_at": now - timedelta(days=14) + timedelta(hours=4),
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
            "created_at": now - timedelta(days=15),
            "sla": now - timedelta(days=14),
            "acknowledged_at": now - timedelta(days=15) + timedelta(hours=5),
            "arrival_verified_at": now - timedelta(days=14),
            "esc": 0,
            "admission_wt": 6.9,
            "discharge_wt": 8.4,
            "target_wt": 9.2,
        },
        {
            "case_id": f"CASE-{sb}-PD60-2",
            "pid": ch_pd60_2,
            "awc": awc2,
            "lgd": lgd2,
            "status": CaseStatus.POST_DISCHARGE_FOLLOWUP.value,
            "flag": ClinicalFlag.SAM_COMPLICATED.value,
            "care": CareLevel.EXPRESS_LANE_NRC.value,
            "express": False,
            "owner_id": f"sb{idx}-aww",
            "owner_role": Role.AWW.value,
            "created_at": now - timedelta(days=30),
            "sla": now + timedelta(days=15),
            "acknowledged_at": now - timedelta(days=30) + timedelta(hours=4),
            "arrival_verified_at": now - timedelta(days=29),
            "esc": 0,
            "admission_wt": 6.8,
            "discharge_wt": 8.2,
            "target_wt": 9.0,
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
            "created_at": now - timedelta(days=2),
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
                arrival_verified_at=cs.get("arrival_verified_at"),
                nrc_admission_date=cs.get("nrc_admission_date"),
                admission_weight_kg=cs.get("admission_wt"),
                discharge_weight_kg=cs.get("discharge_wt"),
                target_weight_kg=cs.get("target_wt"),
                nrc_facility_id=cs.get("nrc_id"),
                created_at=cs.get("created_at", now - timedelta(hours=2)),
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
        db.add(
            PostDischargeTask(
                task_id=f"PDT-{sb}-2-D{day_off:02d}",
                case_id=f"CASE-{sb}-PD60-2",
                pseudonym_id=ch_pd60_2,
                awc_id=awc2,
                day_offset=day_off,
                due_at=now - timedelta(days=30 - day_off),
                status="COMPLETED" if day_off in (7, 15) else "PENDING",
            )
        )
    await db.flush()

    # 5b. Seed deterministic Tier-2 ML Risk Scores (so dropout risk is populated realistically per child)
    ml_seed_specs: list[tuple[str, float, float, list[str]]] = [
        (ch_samc, 92.4, 0.76, ["Severe acute wasting with bilateral oedema", "High caregiver travel/escort barrier", "Urgent NRC stabilization required"]),
        (ch_samc2, 90.1, 0.72, ["Severe acute wasting with feeding difficulty", "Urgent PHC clinical triage & RUTF appetite check"]),
        (ch_nrc, 86.1, 0.68, ["Active NRC inpatient SAM admission", "Post-discharge escort follow-up needed"]),
        (ch_nrc2, 83.4, 0.65, ["Active NRC inpatient SAM stabilization", "Mid-stay weight gain tracking (+0.5 kg)"]),
        (ch_samu, 74.5, 0.58, ["Uncomplicated SAM measurement confirmation needed", "Moderate follow-up dropout likelihood"]),
        (ch_pd60, 71.2, 0.52, ["Active 60-day post-NRC recovery watch", "Fortnightly weigh-in adherence critical"]),
        (ch_pd60_2, 68.9, 0.50, ["Day-30 post-NRC follow-up due today", "Monitor post-discharge weight gain velocity"]),
        (ch_cmam, 66.8, 0.49, ["Community CMAM therapeutic feeding monitoring", "Weekly weight gain verification needed"]),
        (ch_cmam2, 65.1, 0.47, ["Outpatient CMAM follow-up (+0.6 kg over 2 weeks)", "Continue weekly RUTF sachet verification"]),
        (ch_mam, 61.3, 0.44, ["60-day growth faltering trend (-0.5 kg)", "Consecutive WHZ decline to -2.3 SD"]),
        (ch_inf, 59.0, 0.41, ["Young infant (<6m) faltering weight alert", "Exclusive breastfeeding & latch check needed"]),
        (ch_norm, 18.2, 0.12, ["Consistent healthy growth velocity", "On-track immunisation and centre attendance"]),
        (ch_36y, 20.4, 0.14, ["Healthy preschool anthropometric status", "Active SNP attendance at centre"]),
        (pw_hr, 81.0, 0.64, ["Severe maternal anaemia (Hb 6.2 g/dL)", "Urgent ANC/FRU escort tracking required"]),
        (pw_hr2, 79.5, 0.61, ["Severe pregnancy hypertension (BP 154/98)", "Immediate antihypertensive & ANC oversight needed"]),
        (pw_norm, 21.5, 0.15, ["Normal ANC Hb & blood pressure", "Regular monthly ANC checkup adherence"]),
    ]
    for ml_idx, (pid, prio_score, drop_prob, reasons) in enumerate(ml_seed_specs, start=1):
        db.add(
            MlRiskScore(
                score_id=f"ML-{sb}-{ml_idx:02d}",
                pseudonym_id=pid,
                priority_rank_score=prio_score,
                referral_dropout_prob=drop_prob,
                shap_reasons_json=reasons,
                model_version="lgbm-gadchiroli-v1",
                mode="active",
                scored_at=now - timedelta(hours=4),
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
            last_bp_mmhg="122/78",
            hypertension_flag=False,
            status="PREGNANT",
            updated_at=now,
        )
    )
    db.add(
        MaternalProfile(
            mother_pseudonym_id=pw_hr2,
            awc_id=awc2,
            village_lgd_code=lgd2,
            lmp_date=today - timedelta(weeks=31),
            edd_date=today + timedelta(weeks=9),
            gestational_week=31,
            hb_g_dl=9.8,
            anc_weight_kg=52.0,
            ifa_compliant=True,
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
            bp_mmhg="122/78",
            ifa_compliant=False,
            danger_signs_json=["SEVERE_ANAEMIA", "PALLOR_FATIGUE"],
            recorded_by=f"sb{idx}-asha",
            recorded_role="ASHA",
            created_at=now,
        )
    )
    db.add(
        MaternalAncVisit(
            anc_visit_id=f"ANC-{sb}-HR02",
            mother_pseudonym_id=pw_hr2,
            awc_id=awc2,
            visit_date=today,
            gestational_week=31,
            hb_g_dl=9.8,
            weight_kg=52.0,
            bp_mmhg="154/98",
            ifa_compliant=True,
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
            bp_mmhg="122/78",
            hypertension_flag=False,
            action="REFERRED_HIGH_RISK",
            clearance_status="REFERRED",
            note="High-risk severe anaemia (Hb 6.2 g/dL) referral",
            created_at=now,
            updated_at=now,
        )
    )
    db.add(
        AncIntervention(
            intervention_id=f"ANCI-{sb}-002",
            mother_pseudonym_id=pw_hr2,
            awc_id=awc2,
            phc_id=phc_id,
            gestational_week=31,
            hb_g_dl=9.8,
            bp_mmhg="154/98",
            hypertension_flag=True,
            action="REFERRED_HIGH_RISK",
            clearance_status="REFERRED",
            note="High-risk severe gestational hypertension (BP 154/98) referral",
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
        seeded_measurements.append(
            {
                "awc_id": awc1,
                "pseudonym_id": left_pid,
                "measurement_date": today - timedelta(days=10),
                "weight_kg": 9.4,
                "height_cm": 78.0,
                "whz": None,
                "quality_status": QualityStatus.VALID.value,
            }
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

    # 8. Per-AWC Distinct Stock Items (AWC-001 Adequate, AWC-002 Critical Low, AWC-003 Mixed) + Open RUTF Order
    per_awc_stock = {
        awc1: [
            ("RUTF", 45),
            ("THR", 38),
            ("IFA", 60),
            ("F75_F100", 18),
            ("ORS_ZINC", 42),
        ],
        awc2: [
            ("RUTF", 6),
            ("THR", 8),
            ("IFA", 14),
            ("F75_F100", 3),
            ("ORS_ZINC", 9),
        ],
        awc3: [
            ("RUTF", 28),
            ("THR", 22),
            ("IFA", 5),
            ("F75_F100", 12),
            ("ORS_ZINC", 30),
        ],
    }
    for awc_code, items in per_awc_stock.items():
        awc_num = awc_code.rsplit("-", 1)[-1]
        for s_idx, (item_code, qty) in enumerate(items, start=1):
            db.add(
                StockLedgerEntry(
                    entry_id=f"STK-{sb}-{awc_num}-{s_idx:02d}",
                    scope_type="AWC",
                    scope_id=awc_code,
                    item_type=item_code,
                    txn_type="COUNT",
                    delta_units=qty,
                    balance_after=qty,
                    notes=f"Initial {sb} {awc_code} stock",
                    recorded_by=f"sb{idx}-aww",
                    recorded_at=now - timedelta(hours=3),
                )
            )
    db.add(
        StockOrder(
            order_id=f"ORD-{sb}-RUTF-01",
            scope_type="AWC",
            scope_id=awc2,
            item_type="RUTF",
            requested_qty=50,
            received_qty=0,
            status="ORDERED",
            ordered_by=f"sb{idx}-cdpo",
            notes=f"{sb} critical low RUTF replenishment for {awc2}",
            ordered_at=now - timedelta(hours=2),
        )
    )

    # 9. Grievances, Fraud Alert, Supervision Visits, Quality Scores, Pending PLI & CDPO Watch Action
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
            score_pct=62,
            notes=f"{sb} routine supervisory visit (digit heaping audit)",
            created_at=now - timedelta(days=1),
        )
    )
    db.add(
        SupervisionVisit(
            visit_id=f"SUPV-{sb}-002",
            awc_id=awc3,
            sector_id=sector_id,
            block_id=block_id,
            inspector_user_id=f"sb{idx}-sup",
            inspector_role="SUPERVISOR",
            visited_at=now - timedelta(days=2),
            checklist_json={"weighing_scale_calibrated": False, "rutf_register_ok": True},
            score_pct=74,
            notes=f"{sb} FAULTY_SCALE_ALERT weighing scale calibration check",
            created_at=now - timedelta(days=2),
        )
    )

    computed_quality = compute_awc_quality_scores(
        measurements=seeded_measurements,
        awc_sector_map={awc1: sector_id, awc2: sector_id, awc3: sector_id},
        reference_date=today,
    )
    for qres in computed_quality:
        q_num = qres.awc_id.rsplit("-", 1)[-1]
        db.add(
            AwcQualityScore(
                score_id=f"AQS-{sb}-{q_num}",
                awc_id=qres.awc_id,
                sector_id=qres.sector_id,
                computed_date=qres.computed_date,
                quality_score=qres.quality_score,
                digit_heaping_pct=qres.digit_heaping_pct,
                digit_heaping_alert=qres.digit_heaping_alert,
                scale_drift_alert=qres.scale_drift_alert,
                mean_whz_shift=qres.mean_whz_shift,
            )
        )

    cycle_month = now.strftime("%Y-%m")
    db.add(
        IncentiveApproval(
            approval_id=f"PLI-{sb}-AWW",
            cycle_month=cycle_month,
            block_id=block_id,
            awc_id=awc1,
            worker_user_id=f"sb{idx}-aww",
            worker_role="AWW",
            growth_coverage_pct=92.0,
            home_visit_pct=84.0,
            eligible=True,
            amount_inr=500,
            status="PENDING",
            created_at=now - timedelta(hours=6),
        )
    )
    db.add(
        IncentiveApproval(
            approval_id=f"PLI-{sb}-ASHA",
            cycle_month=cycle_month,
            block_id=block_id,
            awc_id=awc1,
            worker_user_id=f"sb{idx}-asha",
            worker_role="ASHA",
            growth_coverage_pct=88.0,
            home_visit_pct=75.0,
            eligible=True,
            amount_inr=250,
            status="PENDING",
            created_at=now - timedelta(hours=6),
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
