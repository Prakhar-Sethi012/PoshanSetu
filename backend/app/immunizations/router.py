from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.immunizations.schemas import ImmunizationRecordWrite
from app.immunizations import service
from app.shared.auth_stub import Principal, apply_rls_context, require_role
from app.shared.db import get_db
from app.shared.enums import Role

router = APIRouter(tags=["immunizations"])

_STAFF_ROLES = (Role.AWW, Role.ASHA, Role.PHC_MO, Role.SUPERVISOR, Role.CDPO)
_READ_ROLES = (*_STAFF_ROLES, Role.BENEFICIARY)


@router.get("/schedule-defaults")
async def get_schedule_defaults() -> list[dict]:
    return service.schedule_defaults()


@router.post("/beneficiaries/{pseudonym_id}/seed-schedule", status_code=201)
async def post_seed_schedule(
    pseudonym_id: str,
    db: AsyncSession = Depends(get_db),
    principal: Principal = Depends(require_role(*_STAFF_ROLES)),
) -> dict:
    await apply_rls_context(db, principal)
    return await service.seed_schedule(db, principal, pseudonym_id)


@router.get("/beneficiaries/{pseudonym_id}")
async def get_beneficiary_immunizations(
    pseudonym_id: str,
    db: AsyncSession = Depends(get_db),
    principal: Principal = Depends(require_role(*_READ_ROLES)),
) -> dict:
    await apply_rls_context(db, principal)
    return await service.beneficiary_records(db, principal, pseudonym_id)


@router.get("/due")
async def get_due_immunizations(
    awc_id: str | None = None,
    days_ahead: int = Query(default=14, ge=0, le=365),
    db: AsyncSession = Depends(get_db),
    principal: Principal = Depends(require_role(*_STAFF_ROLES)),
) -> list[dict]:
    await apply_rls_context(db, principal)
    return await service.due_records(db, principal, awc_id, days_ahead)


@router.post("/records")
async def post_immunization_record(
    request: ImmunizationRecordWrite,
    db: AsyncSession = Depends(get_db),
    principal: Principal = Depends(require_role(Role.AWW, Role.ASHA, Role.PHC_MO)),
) -> dict:
    await apply_rls_context(db, principal)
    return await service.upsert_record(db, principal, request)
