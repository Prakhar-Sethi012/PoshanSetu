from pathlib import Path
import sys
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.models import AuthSession, User
from app.auth.security import (
    create_access_token,
    generate_refresh_token,
    hash_mpin,
    hash_refresh_token,
    refresh_expiry_from_now,
)
from app.auth import otp_store as auth_otp_store
from app.cases.tasks import run_sla_watchdog
from app.cases.triage_controls import reset_local_mo_caps, reset_mo_caps_async
from app.consent import otp_store as consent_otp_store
from app.core.rate_limit import reset_rate_limits
from app.core.redis_client import get_async_redis_client
from app.demo.schemas import (
    DemoResetResponse,
    DemoSwitchRoleRequest,
    DemoSwitchRoleResponse,
    DemoTimeWarpRequest,
    DemoTimeWarpResponse,
)
from app.handovers import otp_store as handover_otp_store
from app.handovers.tasks import run_handover_anticollusion_check
from app.ml_ranker.scorer import set_tier2_mode
from app.shared import clock
from app.shared.audit_stub import log_audit_event
from app.shared.auth_stub import Principal, set_system_rls_context
from app.shared.enums import Role

_PRESET_SECONDS: dict[str, int] = {
    "+2h": 2 * 3600,
    "+48h": 48 * 3600,
    "+7d": 7 * 24 * 3600,
}

_DEMO_PERSONAS: dict[Role, tuple[str, str, str]] = {
    Role.AWW: ("demo-aww-01", "awc_id", "AWC-GDC-001"),
    Role.ASHA: ("demo-asha-01", "village_lgd_code", "538401"),
    Role.SUPERVISOR: ("demo-sup-01", "sector_id", "GDC-SEC-01"),
    Role.CDPO: ("demo-cdpo-01", "block_id", "GDC-BLK-01"),
    Role.PHC_MO: ("demo-phc-01", "phc_id", "PHC-GDC-01"),
    Role.DPO: ("demo-dpo-01", "district_id", "GDC"),
}


def reset_mo_cap_store() -> None:
    """Clear MO daily urgent caps in Redis and process-local fallback."""
    reset_local_mo_caps()


async def _clear_otp_stores() -> None:
    consent_otp_store._LOCAL_OTP_FALLBACK.clear()
    handover_otp_store._LOCAL_HANDOVER_OTP.clear()
    auth_otp_store._LOCAL_AUTH_OTP.clear()
    auth_otp_store._LOCAL_AUTH_COOLDOWN.clear()
    try:
        client = get_async_redis_client()
        for pattern in ("consent:otp:*", "handover:otp:*", "auth:otp:*"):
            keys = [k async for k in client.scan_iter(pattern)]
            if keys:
                await client.delete(*keys)
    except Exception:
        pass


class DemoService:
    async def switch_role(
        self,
        db: AsyncSession,
        req: DemoSwitchRoleRequest,
    ) -> DemoSwitchRoleResponse:
        await set_system_rls_context(db)
        persona_id, scope_field, default_scope = _DEMO_PERSONAS[req.role]
        if req.role == Role.PHC_MO and req.persona_id in {"demo-mo-01", "demo-phc-01"}:
            persona_id = req.persona_id
        effective_scope = (req.scope_id or default_scope).strip()

        scope_kwargs = {
            "awc_id": None,
            "village_lgd_code": None,
            "sector_id": None,
            "block_id": None,
            "phc_id": None,
            "district_id": None,
        }
        scope_kwargs[scope_field] = effective_scope

        user = await db.scalar(select(User).where(User.user_id == persona_id))
        if user is None:
            mpin_hash, mpin_salt = hash_mpin("1234")
            user = User(
                user_id=persona_id,
                phone_or_login=persona_id,
                mpin_hash=mpin_hash,
                mpin_salt=mpin_salt,
                role=req.role.value,
                preferred_locale="mr",
                is_active=True,
                **scope_kwargs,
            )
            db.add(user)
            await db.flush()
        else:
            user.role = req.role.value
            user.is_active = True
            for field, val in scope_kwargs.items():
                setattr(user, field, val)

        now = clock.get_now()
        raw_refresh = generate_refresh_token()
        db.add(
            AuthSession(
                session_id=f"sess-{uuid4().hex}",
                user_id=user.user_id,
                refresh_token_hash=hash_refresh_token(raw_refresh),
                token_family_id=f"fam-{uuid4().hex}",
                revoked=False,
                expires_at=refresh_expiry_from_now(now),
            )
        )

        access_token, _ = create_access_token(
            user_id=user.user_id,
            role=req.role,
            **scope_kwargs,
        )
        principal = Principal(
            user_id=user.user_id,
            role=req.role,
            **scope_kwargs,
        )

        await log_audit_event(
            db,
            actor_id=user.user_id,
            action="DEMO_ROLE_SWITCHED",
            target_id=user.user_id,
            payload={"role": req.role.value, "scope_id": effective_scope},
        )
        await db.commit()

        return DemoSwitchRoleResponse(
            access_token=access_token,
            token_type="bearer",
            principal=principal,
            now_utc=clock.get_now().isoformat(),
        )

    async def time_warp(
        self,
        db: AsyncSession,
        req: DemoTimeWarpRequest,
    ) -> DemoTimeWarpResponse:
        await set_system_rls_context(db)
        prev_now = clock.get_now()
        if req.preset is not None:
            delta_seconds = _PRESET_SECONDS[req.preset]
        else:
            delta_seconds = int(round(float(req.delta_hours or 0.0) * 3600))

        new_offset = clock.advance_time_offset(delta_seconds)
        new_now = clock.get_now()

        watchdog_result = await run_sla_watchdog(db)
        anticollusion_result = await run_handover_anticollusion_check(db)

        await log_audit_event(
            db,
            actor_id="demo-harness",
            action="DEMO_TIME_WARP",
            target_id="virtual-clock",
            payload={
                "preset": req.preset,
                "delta_seconds": delta_seconds,
                "offset_seconds": new_offset,
                "escalations": len(watchdog_result["escalated_cases"]),
                "expired_handovers": anticollusion_result["expired_count"],
            },
        )
        await db.commit()

        return DemoTimeWarpResponse(
            previous_now_utc=prev_now.isoformat(),
            new_now_utc=new_now.isoformat(),
            offset_seconds=new_offset,
            triggered_escalations=watchdog_result["escalated_cases"],
            overdue_post_discharge_tasks=watchdog_result["overdue_post_discharge_tasks"],
            expired_handovers=anticollusion_result["expired_count"],
            flagged_awws=anticollusion_result["flagged_awws"],
        )

    async def reset_demo(self, db: AsyncSession) -> DemoResetResponse:
        await set_system_rls_context(db)
        clock.reset_time_offset()
        await reset_mo_caps_async()
        set_tier2_mode(None)
        await _clear_otp_stores()
        await reset_rate_limits()

        seed_hook_invoked = False
        try:
            backend_root = str(Path(__file__).resolve().parents[2])
            if backend_root not in sys.path:
                sys.path.insert(0, backend_root)
            from scripts.seed_gadchiroli import seed_gadchiroli

            await seed_gadchiroli(reset=True)
            seed_hook_invoked = True
        except Exception:
            seed_hook_invoked = False

        now = clock.get_now()
        await log_audit_event(
            db,
            actor_id="demo-harness",
            action="DEMO_RESET",
            target_id="virtual-clock",
            payload={
                "offset_seconds": 0,
                "seed_hook_invoked": seed_hook_invoked,
            },
        )
        await db.commit()

        return DemoResetResponse(
            status="reset_complete",
            now_utc=now.isoformat(),
            offset_seconds=0,
            seed_hook_invoked=seed_hook_invoked,
        )
