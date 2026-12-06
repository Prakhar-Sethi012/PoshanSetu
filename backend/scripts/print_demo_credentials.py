"""Print seeded demo credentials from PostgreSQL grouped by role.

Run from backend/:
    .\\.venv\\Scripts\\python.exe -m scripts.print_demo_credentials
"""

from __future__ import annotations

import asyncio
from collections import defaultdict

from sqlalchemy import func, select

from app.auth.models import User
from app.beneficiary.models import BeneficiaryAuthAccount
from app.identity.crypto import decrypt_pii
from app.identity.models import Beneficiary
from app.shared.auth_stub import set_system_rls_context
from app.shared.db import AsyncSessionLocal

_ROLE_ORDER = ("AWW", "ASHA", "PHC_MO", "SUPERVISOR", "CDPO", "DPO", "BENEFICIARY")


async def print_credentials() -> None:
    async with AsyncSessionLocal() as db:
        await set_system_rls_context(db)

        users = (
            await db.scalars(
                select(User)
                .where(User.is_active.is_(True))
                .order_by(User.role.asc(), User.user_id.asc())
            )
        ).all()
        ben_accounts = (
            await db.scalars(
                select(BeneficiaryAuthAccount).where(
                    BeneficiaryAuthAccount.is_active.is_(True)
                )
            )
        ).all()
        total_beneficiaries = int(
            (await db.scalar(select(func.count(Beneficiary.pseudonym_id)))) or 0
        )

    grouped: dict[str, list[dict[str, str]]] = defaultdict(list)
    for u in users:
        scope = u.awc_id or u.sector_id or u.block_id or u.phc_id or u.district_id or "-"
        grouped[u.role].append(
            {
                "user_id": u.user_id,
                "login": u.phone_or_login,
                "full_name": u.full_name or "-",
                "mobile": u.mobile_phone or "-",
                "scope": scope,
                "mpin": "1234",
            }
        )

    for acc in ben_accounts:
        try:
            phone = decrypt_pii(acc.phone_enc)
        except Exception:
            phone = f"****{acc.phone_last4}"
        grouped["BENEFICIARY"].append(
            {
                "user_id": acc.account_id,
                "login": phone,
                "full_name": f"Citizen (****{acc.phone_last4})",
                "mobile": phone,
                "scope": "HOUSEHOLD",
                "mpin": "1234",
            }
        )

    print(f"\n=== PoshanSetu Demo Credentials (Total Beneficiaries: {total_beneficiaries}) ===")
    for role in _ROLE_ORDER:
        rows = grouped.get(role, [])
        print(f"\n[{role}] (active: {len(rows)})")
        if not rows:
            print("  (none seeded)")
            continue
        print(f"  {'USER_ID':<22} {'LOGIN / PHONE':<18} {'NAME':<24} {'SCOPE':<14} {'MPIN'}")
        print(f"  {'-'*22} {'-'*18} {'-'*24} {'-'*14} {'----'}")
        for r in rows[:10]:
            print(
                f"  {r['user_id']:<22} {r['login']:<18} {r['full_name'][:24]:<24} {r['scope']:<14} {r['mpin']}"
            )
        if len(rows) > 10:
            print(f"  ... and {len(rows) - 10} more {role} accounts")


if __name__ == "__main__":
    asyncio.run(print_credentials())
