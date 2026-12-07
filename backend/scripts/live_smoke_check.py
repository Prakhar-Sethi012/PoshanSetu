"""Live-mode end-to-end smoke check against http://localhost:8000.

Run from backend/:
    .\\.venv\\Scripts\\python.exe -m scripts.live_smoke_check
"""

from __future__ import annotations

import asyncio
from datetime import datetime, timezone
import os
from uuid import uuid4

import httpx
from sqlalchemy import select

from app.auth.models import User
from app.beneficiary.models import HouseholdMember
from app.shared.auth_stub import set_system_rls_context
from app.shared.db import AsyncSessionLocal

BASE_URL = os.getenv("POSHAN_API_BASE_URL", "http://localhost:8000").rstrip("/")


async def _find_staff_logins() -> dict[str, str]:
    roles = ("AWW", "ASHA", "PHC_MO", "SUPERVISOR", "CDPO", "DPO")
    out: dict[str, str] = {}
    async with AsyncSessionLocal() as db:
        await set_system_rls_context(db)
        for role in roles:
            user = await db.scalar(
                select(User)
                .where(User.role == role, User.is_active.is_(True), User.user_id.like("demo-%"))
                .order_by(User.user_id.asc())
                .limit(1)
            )
            if user is not None:
                out[role] = user.phone_or_login
    return out


async def _find_demo_household_pid() -> str | None:
    async with AsyncSessionLocal() as db:
        await set_system_rls_context(db)
        hm = await db.scalar(
            select(HouseholdMember)
            .where(HouseholdMember.account_id == "ACC-DEMO-GDC-01")
            .limit(1)
        )
        return hm.pseudonym_id if hm else None


async def run_smoke() -> None:
    staff_logins = await _find_staff_logins()
    sample_pid = await _find_demo_household_pid()
    results: list[tuple[str, bool, str]] = []

    async with httpx.AsyncClient(base_url=BASE_URL, timeout=15.0) as client:
        # Staff roles
        for role in ("AWW", "ASHA", "PHC_MO", "SUPERVISOR", "CDPO", "DPO"):
            login_id = staff_logins.get(role)
            if not login_id:
                results.append((role, False, "No active seeded user found"))
                continue
            r_login = await client.post(
                "/api/v1/auth/login",
                json={"phone_or_login": login_id, "mpin": "1234"},
            )
            if r_login.status_code != 200:
                results.append((role, False, f"Login failed ({r_login.status_code})"))
                continue
            token = r_login.json()["access_token"]
            hdr = {"Authorization": f"Bearer {token}"}

            if role == "AWW":
                r1 = await client.get("/api/v1/aww/centre-status", headers=hdr)
                r2 = await client.post(
                    "/api/v1/sync/outbox",
                    headers=hdr,
                    json={
                        "events": [
                            {
                                "client_event_id": str(uuid4()),
                                "event_type": "ASHA_VISIT",
                                "captured_at_device_utc": datetime.now(timezone.utc).isoformat(),
                                "payload": {"visit_type": "HBNC", "danger_signs": []},
                            }
                        ]
                    },
                )
                ok = r1.status_code == 200 and r2.status_code == 200
                results.append((role, ok, f"centre-status={r1.status_code}, outbox={r2.status_code}"))
            elif role == "ASHA":
                r1 = await client.get("/api/v1/asha/visits", headers=hdr)
                ok = r1.status_code == 200
                results.append((role, ok, f"asha/visits={r1.status_code}"))
            elif role == "PHC_MO":
                r1 = await client.get("/api/v1/phc/inbox", headers=hdr)
                ok = r1.status_code == 200
                results.append((role, ok, f"phc/inbox={r1.status_code}"))
            elif role == "SUPERVISOR":
                r1 = await client.get("/api/v1/analytics/centre-scorecards", headers=hdr)
                r2 = await client.get("/api/v1/oversight/grievances", headers=hdr)
                ok = r1.status_code == 200 and r2.status_code == 200
                results.append((role, ok, f"scorecards={r1.status_code}, grievances={r2.status_code}"))
            elif role == "CDPO":
                r1 = await client.get(f"/api/v1/cdpo/block-summary?month={datetime.now(timezone.utc):%Y-%m}", headers=hdr)
                r2 = await client.get("/api/v1/analytics/accountability-kpis", headers=hdr)
                r_pii = await client.get("/api/v1/identity/beneficiaries?limit=5", headers=hdr)
                pii_safe = "child_name" not in r_pii.text
                ok = r1.status_code == 200 and r2.status_code == 200 and pii_safe
                results.append((role, ok, f"block-summary={r1.status_code}, kpis={r2.status_code}, zero-pii={pii_safe}"))
            elif role == "DPO":
                r1 = await client.get("/api/v1/analytics/accountability-kpis", headers=hdr)
                r2 = await client.get("/api/v1/governance/incidents", headers=hdr)
                r3 = await client.get("/api/v1/governance/validation-report", headers=hdr)
                r_pii = await client.get("/api/v1/identity/beneficiaries?limit=5", headers=hdr)
                pii_safe = r_pii.status_code == 403 or "child_name" not in r_pii.text
                ok = r1.status_code == 200 and r2.status_code == 200 and r3.status_code == 200 and pii_safe
                results.append((role, ok, f"kpis={r1.status_code}, incidents={r2.status_code}, val={r3.status_code}, zero-pii={pii_safe}"))

        # Beneficiary role
        r_ben = await client.post(
            "/api/v1/beneficiary/auth/login",
            json={"phone": "9876543210", "mpin": "1234"},
        )
        if r_ben.status_code != 200:
            results.append(("BENEFICIARY", False, f"Login failed ({r_ben.status_code})"))
        else:
            ben_hdr = {"Authorization": f"Bearer {r_ben.json()['access_token']}"}
            r_dash = await client.get("/api/v1/beneficiary/dashboard", headers=ben_hdr)
            c_status = 200
            if sample_pid:
                r_con = await client.get(f"/api/v1/consent/{sample_pid}", headers=ben_hdr)
                c_status = r_con.status_code
            ok = r_dash.status_code == 200 and c_status == 200
            results.append(("BENEFICIARY", ok, f"dashboard={r_dash.status_code}, consent={c_status}"))

    print("\n+--------------+--------+--------------------------------------------------------------+")
    print("| Role         | Status | Checks                                                       |")
    print("+--------------+--------+--------------------------------------------------------------+")
    for role, ok, detail in results:
        st = "PASS" if ok else "FAIL"
        print(f"| {role:<12} | {st:<6} | {detail:<60} |")
    print("+--------------+--------+--------------------------------------------------------------+")


if __name__ == "__main__":
    asyncio.run(run_smoke())
