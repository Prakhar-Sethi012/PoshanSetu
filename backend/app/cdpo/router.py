from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.cdpo.models import AwcDirectory, CdpoWatchAction, IncentiveApproval
from app.cdpo.schemas import (
    AwcCreate,
    AwcUpdate,
    IncentiveDecision,
    MpinReset,
    StaffCreate,
    StaffUpdate,
    WatchActionCreate,
)
from app.cdpo import service
from app.shared.auth_stub import Principal, apply_rls_context, require_role
from app.shared.db import get_db
from app.shared.enums import Role

router = APIRouter(tags=["CDPO Phase 4"])

_MONTH_PATTERN = r"^\d{4}-(0[1-9]|1[0-2])$"
_WATCH_ACTION_TYPES = {
    "ISSUE_NOTICE",
    "APPROVE_RATION_OVERRIDE",
    "ASSIGN_RELIEF_WORKER",
    "ROUTE_TO_NRC_MO",
    "PAUSE_AUTO_ROUTING",
}


def _action_response(action: CdpoWatchAction) -> dict:
    return {
        "action_id": action.action_id,
        "block_id": action.block_id,
        "awc_id": action.awc_id,
        "case_id": action.case_id,
        "handover_id": action.handover_id,
        "target_user_id": action.target_user_id,
        "action_type": action.action_type,
        "reason": action.reason,
        "metadata_json": action.metadata_json,
        "actor_user_id": action.actor_user_id,
        "created_at": action.created_at,
    }


def _awc_response(awc: AwcDirectory) -> dict:
    return {
        "awc_id": awc.awc_id,
        "awc_name": awc.awc_name,
        "village_lgd_code": awc.village_lgd_code,
        "sector_id": awc.sector_id,
        "block_id": awc.block_id,
        "phc_id": awc.phc_id,
        "district_id": awc.district_id,
        "is_active": awc.is_active,
        "created_by": awc.created_by,
        "created_at": awc.created_at,
        "updated_at": awc.updated_at,
    }


def _approval_response(approval: IncentiveApproval) -> dict:
    return {
        "approval_id": approval.approval_id,
        "cycle_month": approval.cycle_month,
        "block_id": approval.block_id,
        "awc_id": approval.awc_id,
        "worker_user_id": approval.worker_user_id,
        "worker_role": approval.worker_role,
        "growth_coverage_pct": approval.growth_coverage_pct,
        "home_visit_pct": approval.home_visit_pct,
        "eligible": approval.eligible,
        "amount_inr": approval.amount_inr,
        "status": approval.status,
        "approved_by": approval.approved_by,
        "approved_at": approval.approved_at,
        "notes": approval.notes,
        "created_at": approval.created_at,
    }


def _staff_response(user) -> dict:
    return {
        "user_id": user.user_id,
        "full_name": user.full_name,
        "mobile": user.mobile_phone,
        "role": user.role,
        "awc_id": user.awc_id,
        "village_lgd_code": user.village_lgd_code,
        "sector_id": user.sector_id,
        "block_id": user.block_id,
        "district_id": user.district_id,
        "is_active": user.is_active,
    }


@router.get("/block-summary")
async def get_block_summary(
    month: str = Query(pattern=_MONTH_PATTERN),
    db: AsyncSession = Depends(get_db),
    principal: Principal = Depends(require_role(Role.CDPO, Role.DPO)),
) -> dict:
    await apply_rls_context(db, principal)
    return await service.block_summary(db, principal, month)


@router.get("/watch-list")
async def get_watch_list(
    db: AsyncSession = Depends(get_db),
    principal: Principal = Depends(require_role(Role.CDPO, Role.DPO)),
) -> list[dict]:
    await apply_rls_context(db, principal)
    return await service.watch_list(db, principal)


@router.get("/watch-actions")
async def get_watch_actions(
    awc_id: str | None = None,
    action_type: str | None = None,
    days: int | None = Query(default=None, ge=1, le=365),
    db: AsyncSession = Depends(get_db),
    principal: Principal = Depends(require_role(Role.CDPO, Role.DPO)),
) -> list[dict]:
    await apply_rls_context(db, principal)
    if action_type and action_type not in _WATCH_ACTION_TYPES:
        raise HTTPException(status_code=422, detail="Unsupported action_type")
    actions = await service.list_watch_actions(db, principal, awc_id, action_type, days=days)
    return [_action_response(action) for action in actions]


@router.post("/watch-actions", status_code=201)
async def post_watch_action(
    request: WatchActionCreate,
    db: AsyncSession = Depends(get_db),
    principal: Principal = Depends(require_role(Role.CDPO)),
) -> dict:
    await apply_rls_context(db, principal)
    action = await service.create_watch_action(db, principal, request)
    return _action_response(action)


@router.post("/incentives/compute")
async def post_compute_incentives(
    month: str = Query(default=None, pattern=_MONTH_PATTERN),
    db: AsyncSession = Depends(get_db),
    principal: Principal = Depends(require_role(Role.CDPO)),
) -> dict:
    await apply_rls_context(db, principal)
    return await service.compute_incentives(db, principal, month or service.current_month())


@router.get("/incentives")
async def get_incentives(
    month: str = Query(default=None, pattern=_MONTH_PATTERN),
    status: str | None = None,
    db: AsyncSession = Depends(get_db),
    principal: Principal = Depends(require_role(Role.CDPO, Role.DPO)),
) -> list[dict]:
    await apply_rls_context(db, principal)
    selected_month = month or service.current_month()
    if status and status not in {"PENDING", "APPROVED", "HELD"}:
        raise HTTPException(status_code=422, detail="Unsupported incentive status")
    existing_stmt = select(IncentiveApproval.approval_id).where(
        IncentiveApproval.cycle_month == selected_month
    )
    if principal.role == Role.CDPO:
        existing_stmt = existing_stmt.where(
            IncentiveApproval.block_id == principal.block_id
        )
    else:
        existing_stmt = existing_stmt.where(
            IncentiveApproval.awc_id.in_(
                select(AwcDirectory.awc_id).where(
                    AwcDirectory.district_id == principal.district_id
                )
            )
        )
    existing = await db.scalar(existing_stmt.limit(1))
    if existing is None and principal.role == Role.CDPO:
        await service.compute_incentives(db, principal, selected_month)
    return await service.list_incentives(db, principal, selected_month, status)


@router.post("/incentives/{approval_id}/decision")
async def post_incentive_decision(
    approval_id: str,
    request: IncentiveDecision,
    db: AsyncSession = Depends(get_db),
    principal: Principal = Depends(require_role(Role.CDPO)),
) -> dict:
    await apply_rls_context(db, principal)
    return _approval_response(
        await service.decide_incentive(db, principal, approval_id, request)
    )


@router.get("/awcs")
async def get_awcs(
    db: AsyncSession = Depends(get_db),
    principal: Principal = Depends(require_role(Role.CDPO, Role.DPO)),
) -> list[dict]:
    await apply_rls_context(db, principal)
    return await service.list_awcs(db, principal)


@router.post("/awcs", status_code=201)
async def post_awc(
    request: AwcCreate,
    db: AsyncSession = Depends(get_db),
    principal: Principal = Depends(require_role(Role.CDPO)),
) -> dict:
    await apply_rls_context(db, principal)
    return _awc_response(await service.create_awc(db, principal, request))


@router.patch("/awcs/{awc_id}")
async def patch_awc(
    awc_id: str,
    request: AwcUpdate,
    db: AsyncSession = Depends(get_db),
    principal: Principal = Depends(require_role(Role.CDPO)),
) -> dict:
    await apply_rls_context(db, principal)
    return _awc_response(await service.update_awc(db, principal, awc_id, request))


@router.get("/staff")
async def get_staff(
    role: str | None = None,
    awc_id: str | None = None,
    active_only: bool = True,
    db: AsyncSession = Depends(get_db),
    principal: Principal = Depends(require_role(Role.CDPO, Role.DPO)),
) -> list[dict]:
    await apply_rls_context(db, principal)
    return await service.list_staff(db, principal, role, awc_id, active_only)


@router.post("/staff", status_code=201)
async def post_staff(
    request: StaffCreate,
    db: AsyncSession = Depends(get_db),
    principal: Principal = Depends(require_role(Role.CDPO)),
) -> dict:
    await apply_rls_context(db, principal)
    return _staff_response(await service.create_staff(db, principal, request))


@router.patch("/staff/{user_id}")
async def patch_staff(
    user_id: str,
    request: StaffUpdate,
    db: AsyncSession = Depends(get_db),
    principal: Principal = Depends(require_role(Role.CDPO)),
) -> dict:
    await apply_rls_context(db, principal)
    return _staff_response(await service.update_staff(db, principal, user_id, request))


@router.post("/staff/{user_id}/reset-mpin")
async def post_staff_mpin_reset(
    user_id: str,
    request: MpinReset,
    db: AsyncSession = Depends(get_db),
    principal: Principal = Depends(require_role(Role.CDPO)),
) -> dict:
    await apply_rls_context(db, principal)
    return await service.reset_staff_mpin(db, principal, user_id, request)


@router.get("/visit-logs")
async def get_visit_logs(
    month: str | None = Query(default=None, pattern=_MONTH_PATTERN),
    awc_id: str | None = None,
    db: AsyncSession = Depends(get_db),
    principal: Principal = Depends(require_role(Role.CDPO, Role.DPO)),
) -> list[dict]:
    await apply_rls_context(db, principal)
    return await service.visit_logs(db, principal, month, awc_id)


@router.get("/sync-logs")
async def get_sync_logs(
    awc_id: str | None = None,
    limit: int = Query(default=50, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    principal: Principal = Depends(require_role(Role.CDPO, Role.DPO)),
) -> dict:
    await apply_rls_context(db, principal)
    return await service.sync_logs(db, principal, awc_id, limit)
