import hashlib
import hmac
import re
import secrets
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.security import hash_mpin
from app.beneficiary.models import BeneficiaryAuthAccount, HouseholdMember
from app.core.config import get_settings
from app.handovers.models import ChildQrCard
from app.handovers.qr import sign_child_card_qr
from app.identity.crypto import decrypt_pii, encrypt_pii
from app.identity.models import Beneficiary, GuardianContact
from app.shared.auth_stub import Principal, apply_rls_context, set_system_rls_context


def normalize_household_phone(raw: str | None) -> str | None:
    """Normalize a guardian/beneficiary phone string to 10 digits if valid."""
    if not raw:
        return None
    digits = re.sub(r"\D", "", raw)
    if len(digits) > 10 and digits.startswith("91"):
        digits = digits[-10:]
    if len(digits) != 10:
        return None
    return digits


def hmac_household_phone(phone10: str) -> str:
    """Deterministic HMAC-SHA256 matching BeneficiaryService._hmac_phone."""
    secret = get_settings().pseudonym_hmac_secret.encode("utf-8")
    return hmac.new(secret, f"phone:{phone10}".encode("utf-8"), hashlib.sha256).hexdigest()


async def ensure_household_account_link(
    db: AsyncSession,
    *,
    pseudonym_id: str,
    category: str,
    guardian_phone: str | None,
    relation: str | None = None,
    preferred_locale: str = "mr",
    account_id: str | None = None,
    restore_principal: Principal | None = None,
) -> BeneficiaryAuthAccount | None:
    """
    Find-or-create a BeneficiaryAuthAccount for a shared household phone and
    link pseudonym_id via HouseholdMember without rejecting duplicate phones.
    """
    phone10 = normalize_household_phone(guardian_phone)
    if phone10 is None and not account_id:
        return None

    await set_system_rls_context(db)
    try:
        account: BeneficiaryAuthAccount | None = None
        if account_id:
            account = await db.scalar(
                select(BeneficiaryAuthAccount).where(
                    BeneficiaryAuthAccount.account_id == account_id
                )
            )
        if account is None and phone10 is not None:
            phone_hmac = hmac_household_phone(phone10)
            account = await db.scalar(
                select(BeneficiaryAuthAccount).where(
                    BeneficiaryAuthAccount.phone_hmac == phone_hmac
                )
            )
            if account is None:
                mpin_hash, mpin_salt = hash_mpin(f"{secrets.randbelow(10000):04d}")
                locale_val = (
                    preferred_locale if preferred_locale in {"en", "mr", "hi"} else "mr"
                )
                account = BeneficiaryAuthAccount(
                    account_id=f"ACC-{uuid4().hex[:12].upper()}",
                    phone_hmac=phone_hmac,
                    phone_enc=encrypt_pii(phone10),
                    phone_last4=phone10[-4:],
                    mpin_hash=mpin_hash,
                    mpin_salt=mpin_salt,
                    preferred_locale=locale_val,
                    sms_prefs_json={
                        "complaint_updates": True,
                        "ration_reminders": True,
                        "vaccine_reminders": True,
                        "checkup_reminders": True,
                    },
                )
                db.add(account)
                await db.flush()

        if account is None:
            return None

        existing_link = await db.scalar(
            select(HouseholdMember).where(
                HouseholdMember.account_id == account.account_id,
                HouseholdMember.pseudonym_id == pseudonym_id,
            )
        )
        if existing_link is None:
            resolved_relation = relation or (
                "MOTHER" if category in {"PREGNANT", "LACTATING"} else "FAMILY"
            )
            db.add(
                HouseholdMember(
                    link_id=f"HM-{uuid4().hex[:12].upper()}",
                    account_id=account.account_id,
                    pseudonym_id=pseudonym_id,
                    relation=resolved_relation,
                    category=category or "CHILD",
                )
            )
            await db.flush()
        return account
    finally:
        if restore_principal is not None:
            await apply_rls_context(db, restore_principal)


async def collect_household_links(
    db: AsyncSession,
    account: BeneficiaryAuthAccount,
) -> tuple[list[HouseholdMember], dict[str, Beneficiary]]:
    """
    Return all beneficiaries linked via HouseholdMember OR matching the household's
    normalized phone in guardian_contacts (non-deleted), without truncation.
    """
    links = list(
        (
            await db.scalars(
                select(HouseholdMember)
                .where(HouseholdMember.account_id == account.account_id)
                .order_by(HouseholdMember.created_at.asc())
            )
        ).all()
    )
    pids = [lk.pseudonym_id for lk in links]
    ben_map: dict[str, Beneficiary] = {}
    if pids:
        bens = (
            await db.scalars(
                select(Beneficiary).where(
                    Beneficiary.pseudonym_id.in_(pids),
                    Beneficiary.deleted_at.is_(None),
                )
            )
        ).all()
        ben_map = {b.pseudonym_id: b for b in bens}

    # Preserve order for active linked members first
    ordered_links: list[HouseholdMember] = [
        lk for lk in links if lk.pseudonym_id in ben_map
    ]
    seen_pids: set[str] = {lk.pseudonym_id for lk in ordered_links}

    account_phone10: str | None = None
    try:
        account_phone10 = normalize_household_phone(decrypt_pii(account.phone_enc))
    except Exception:
        account_phone10 = None

    if account_phone10:
        gc_rows = (
            await db.execute(
                select(GuardianContact, Beneficiary)
                .join(Beneficiary, Beneficiary.pseudonym_id == GuardianContact.pseudonym_id)
                .where(
                    GuardianContact.phone_last4 == account_phone10[-4:],
                    Beneficiary.deleted_at.is_(None),
                )
                .order_by(Beneficiary.created_at.asc())
            )
        ).all()
        for gc, ben in gc_rows:
            if ben.pseudonym_id in seen_pids:
                continue
            try:
                contact_phone10 = normalize_household_phone(decrypt_pii(gc.phone_enc))
            except Exception:
                continue
            if contact_phone10 != account_phone10:
                continue
            seen_pids.add(ben.pseudonym_id)
            ben_map[ben.pseudonym_id] = ben
            ordered_links.append(
                HouseholdMember(
                    link_id=f"HM-AUTO-{ben.pseudonym_id[:12]}",
                    account_id=account.account_id,
                    pseudonym_id=ben.pseudonym_id,
                    relation=(
                        "MOTHER"
                        if ben.beneficiary_type in {"PREGNANT", "LACTATING"}
                        else "FAMILY"
                    ),
                    category=ben.beneficiary_type,
                )
            )

    return ordered_links, ben_map


async def build_member_qr_payload_map(
    db: AsyncSession,
    ben_map: dict[str, Beneficiary],
) -> dict[str, str]:
    """Build real HMAC-signed PS:C:<pid>:<awc_id>:v<N>:<sig8> QR payloads for household members."""
    if not ben_map:
        return {}
    pids = list(ben_map.keys())
    active_cards = (
        await db.scalars(
            select(ChildQrCard)
            .where(
                ChildQrCard.pseudonym_id.in_(pids),
                ChildQrCard.status == "ACTIVE",
            )
            .order_by(ChildQrCard.card_version.desc())
        )
    ).all()
    active_by_pid: dict[str, ChildQrCard] = {}
    for card in active_cards:
        if card.pseudonym_id not in active_by_pid:
            active_by_pid[card.pseudonym_id] = card

    out: dict[str, str] = {}
    for pid, ben in ben_map.items():
        card = active_by_pid.get(pid)
        awc_id = (card.awc_id if card and card.awc_id else ben.awc_id) or ""
        if not awc_id:
            continue
        card_version = card.card_version if card else 1
        qr_payload, _ = sign_child_card_qr(pid, awc_id, card_version=card_version)
        out[pid] = qr_payload
    return out
