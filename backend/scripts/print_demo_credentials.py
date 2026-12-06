"""Print seeded demo credentials from PostgreSQL grouped by role.

Run from backend/:
    .\\.venv\\Scripts\\python.exe -m scripts.print_demo_credentials
    .\\.venv\\Scripts\\python.exe -m scripts.print_demo_credentials --ensure-demo-users
    .\\.venv\\Scripts\\python.exe -m scripts.print_demo_credentials --all
"""

from __future__ import annotations

import argparse
import asyncio
from collections import defaultdict

from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert as pg_insert

from app.auth.models import User
from app.auth.security import hash_mpin
from app.beneficiary.models import BeneficiaryAuthAccount
from app.identity.crypto import decrypt_pii
from app.identity.models import Beneficiary
from app.shared.auth_stub import set_system_rls_context
from app.shared.db import AsyncSessionLocal

_ROLE_ORDER = ("AWW", "ASHA", "PHC_MO", "SUPERVISOR", "CDPO", "DPO", "BENEFICIARY")

_DEMO_STAFF_SPECS = [
    ("demo-aww-01", "Sunita Gawande", "AWW", "AWC-GDC-001", "538401", "GDC-SEC-01", "GDC-BLK-01", "PHC-GDC-01", "GDC"),
    ("demo-asha-01", "Meena Madavi", "ASHA", None, "538401", "GDC-SEC-01", "GDC-BLK-01", "PHC-GDC-01", "GDC"),
    ("demo-mo-01", "Dr. Ananya Deshmukh", "PHC_MO", None, None, None, "GDC-BLK-01", "PHC-GDC-01", "GDC"),
    ("demo-sup-01", "Kavita Meshram", "SUPERVISOR", None, None, "GDC-SEC-01", "GDC-BLK-01", None, "GDC"),
    ("demo-cdpo-01", "Rajesh Kulkarni", "CDPO", None, None, None, "GDC-BLK-01", None, "GDC"),
    ("demo-dpo-01", "Suresh Deshpande", "DPO", None, None, None, None, None, "GDC"),
]


async def _ensure_demo_users() -> None:
    mpin_hash, mpin_salt = hash_mpin("1234")
    async with AsyncSessionLocal() as db:
        await set_system_rls_context(db)
        for uid, name, role, awc, village, sec, blk, phc, dist in _DEMO_STAFF_SPECS:
            stmt = (
                pg_insert(User)
                .values(
                    user_id=uid,
                    phone_or_login=uid,
                    mpin_hash=mpin_hash,
                    mpin_salt=mpin_salt,
                    role=role,
                    awc_id=awc,
                    village_lgd_code=village,
                    sector_id=sec,
                    block_id=blk,
                    phc_id=phc,
                    district_id=dist,
                    full_name=name,
                    is_active=True,
                    designation_status="ACTIVE",
                    pin_reset_required=False,
                )
                .on_conflict_do_update(
                    index_elements=["user_id"],
                    set_={
                        "phone_or_login": uid,
                        "mpin_hash": mpin_hash,
                        "mpin_salt": mpin_salt,
                        "role": role,
                        "awc_id": awc,
                        "village_lgd_code": village,
                        "sector_id": sec,
                        "block_id": blk,
                        "phc_id": phc,
                        "district_id": dist,
                        "full_name": name,
                        "is_active": True,
                    },
                )
            )
            await db.execute(stmt)
        await db.commit()


async def print_credentials(*, ensure_demo: bool = False, show_all: bool = False) -> None:
    if ensure_demo:
        await _ensure_demo_users()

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

    grouped_all: dict[str, list[dict[str, str]]] = defaultdict(list)
    primary_rows: list[dict[str, str]] = []

    for u in users:
        scope = u.awc_id or u.sector_id or u.block_id or u.phc_id or u.district_id or "-"
        row = {
            "role": u.role,
            "user_id": u.user_id,
            "login": u.phone_or_login,
            "full_name": u.full_name or "-",
            "scope": scope,
            "mpin": "1234",
        }
        grouped_all[u.role].append(row)
        if u.user_id.startswith("demo-"):
            primary_rows.append(row)

    for acc in ben_accounts:
        try:
            phone = decrypt_pii(acc.phone_enc)
        except Exception:
            phone = f"****{acc.phone_last4}"
        row = {
            "role": "BENEFICIARY",
            "user_id": acc.account_id,
            "login": phone,
            "full_name": f"Citizen (****{acc.phone_last4})",
            "scope": "HOUSEHOLD",
            "mpin": "1234",
        }
        grouped_all["BENEFICIARY"].append(row)
        if acc.account_id.startswith("ACC-DEMO-"):
            primary_rows.append(row)

    print(f"\n=== Primary Demo Accounts (Total Beneficiaries: {total_beneficiaries}) ===")
    if not primary_rows:
        print("  (none found — run with --ensure-demo-users to create clean demo-* accounts)")
    else:
        print(f"  {'ROLE':<12} {'LOGIN / PHONE':<16} {'NAME':<24} {'SCOPE':<14} {'MPIN'}")
        print(f"  {'-'*12} {'-'*16} {'-'*24} {'-'*14} {'----'}")
        order_idx = {r: i for i, r in enumerate(_ROLE_ORDER)}
        for r in sorted(primary_rows, key=lambda x: order_idx.get(x["role"], 99)):
            print(
                f"  {r['role']:<12} {r['login']:<16} {r['full_name'][:24]:<24} {r['scope']:<14} {r['mpin']}"
            )

    if show_all:
        for role in _ROLE_ORDER:
            rows = grouped_all.get(role, [])
            print(f"\n[{role}] (active: {len(rows)})")
            for r in rows[:15]:
                print(
                    f"  {r['user_id']:<22} {r['login']:<18} {r['full_name'][:24]:<24} {r['scope']:<14} {r['mpin']}"
                )
            if len(rows) > 15:
                print(f"  ... and {len(rows) - 15} more")


def main() -> None:
    parser = argparse.ArgumentParser(description="Print PoshanSetu demo credentials.")
    parser.add_argument(
        "--ensure-demo-users",
        action="store_true",
        help="Idempotently create/update clean demo-* accounts for all 6 staff roles.",
    )
    parser.add_argument(
        "--all",
        action="store_true",
        help="Include all active DB users in addition to Primary Demo Accounts.",
    )
    args = parser.parse_args()
    asyncio.run(print_credentials(ensure_demo=args.ensure_demo_users, show_all=args.all))


if __name__ == "__main__":
    main()
