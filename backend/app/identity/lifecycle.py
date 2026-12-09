from datetime import date, timedelta
from typing import Literal
from uuid import uuid4

from fastapi import HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.identity.models import (
    Beneficiary,
    BeneficiaryPii,
    BirthRecord,
    MaternalProfile,
    MotherChildLink,
)
from app.identity.service import mint_keyed_pseudonym
from app.shared.audit_stub import log_audit_event
from app.shared.auth_stub import Principal, apply_rls_context, set_system_rls_context
from app.shared.clock import get_now
from app.identity.crypto import encrypt_pii


class MoveToLactatingRequest(BaseModel):
    delivery_date: date | None = None
    baby_name: str | None = Field(default=None, min_length=1, max_length=120)
    baby_sex: Literal["M", "F"] | None = None
    birth_weight_kg: float | None = Field(default=None, ge=0.4, le=7.0)
    outcome_notes: str | None = Field(default=None, max_length=500)


class MoveToLactatingResponse(BaseModel):
    mother_pseudonym_id: str
    beneficiary_type: str
    lactating_since: date
    baby_pseudonym_id: str | None = None
    maternal_status: str


class MigrateBeneficiaryRequest(BaseModel):
    direction: Literal["OUT", "IN"]
    target_awc_id: str | None = None
    target_sector_id: str | None = None
    target_block_id: str | None = None
    target_district_id: str | None = None
    destination_notes: str | None = Field(default=None, max_length=500)


class MigrateBeneficiaryResponse(BaseModel):
    pseudonym_id: str
    direction: str
    awc_id: str
    migration_status: str


class CategoryChangeItem(BaseModel):
    pseudonym_id: str
    awc_id: str
    dob: date
    age_months: int
    current_band: str
    upcoming_band: str
    days_to_transition: int


class TenureRecordItem(BaseModel):
    pseudonym_id: str
    awc_id: str
    beneficiary_type: str
    status: str
    migration_status: str
    dob: date
    age_months: int
    reason: str


def _scope_beneficiary_query(stmt, principal: Principal):
    if principal.awc_id:
        return stmt.where(Beneficiary.awc_id == principal.awc_id)
    if principal.sector_id:
        return stmt.where(Beneficiary.sector_id == principal.sector_id)
    if principal.block_id:
        return stmt.where(Beneficiary.block_id == principal.block_id)
    if principal.district_id:
        return stmt.where(Beneficiary.district_id == principal.district_id)
    return stmt


async def move_to_lactating(
    db: AsyncSession,
    principal: Principal,
    pseudonym_id: str,
    req: MoveToLactatingRequest,
) -> MoveToLactatingResponse:
    await apply_rls_context(db, principal)
    ben = await db.scalar(
        select(Beneficiary).where(
            Beneficiary.pseudonym_id == pseudonym_id,
            Beneficiary.deleted_at.is_(None),
        )
    )
    if ben is None:
        raise HTTPException(status_code=404, detail="Beneficiary not found")

    today = get_now().date()
    delivery_dt = req.delivery_date or today
    if delivery_dt > today:
        raise HTTPException(
            status_code=422,
            detail="delivery_date cannot be in the future",
        )
    if delivery_dt < today - timedelta(days=183):
        raise HTTPException(
            status_code=422,
            detail="delivery_date cannot be older than 6 months (183 days)",
        )
    ben.beneficiary_type = "LACTATING"
    ben.lactating_since = delivery_dt

    mat = await db.scalar(
        select(MaternalProfile).where(
            MaternalProfile.mother_pseudonym_id == pseudonym_id
        )
    )
    if mat is None:
        mat = MaternalProfile(
            mother_pseudonym_id=pseudonym_id,
            awc_id=ben.awc_id,
            village_lgd_code=ben.village_lgd_code,
            status="LACTATING",
            delivery_date=delivery_dt,
            outcome_notes=req.outcome_notes,
        )
        db.add(mat)
    else:
        mat.status = "LACTATING"
        mat.delivery_date = delivery_dt
        if req.outcome_notes:
            mat.outcome_notes = req.outcome_notes

    baby_pid: str | None = None
    if req.baby_name and req.baby_sex:
        src_ref = f"NB-{uuid4().hex[:10].upper()}"
        baby_pid = mint_keyed_pseudonym(ben.block_id, ben.awc_id, src_ref)
        db.add(
            Beneficiary(
                pseudonym_id=baby_pid,
                source_child_ref=src_ref,
                awc_id=ben.awc_id,
                village_lgd_code=ben.village_lgd_code,
                sector_id=ben.sector_id,
                block_id=ben.block_id,
                district_id=ben.district_id,
                sex=req.baby_sex,
                dob=delivery_dt,
                beneficiary_type="CHILD",
                status="ACTIVE",
            )
        )
        await db.flush()
        ben.baby_pseudonym_id = baby_pid

        await set_system_rls_context(db)
        mother_pii = await db.scalar(
            select(BeneficiaryPii).where(BeneficiaryPii.pseudonym_id == pseudonym_id)
        )
        mother_name_enc = (
            mother_pii.child_name_enc if mother_pii else encrypt_pii("Mother").encode("utf-8")
        )
        db.add(
            BeneficiaryPii(
                pseudonym_id=baby_pid,
                child_name_enc=encrypt_pii(req.baby_name).encode("utf-8"),
                mother_name_enc=mother_name_enc,
                dob_enc=encrypt_pii(delivery_dt.isoformat()).encode("utf-8"),
                village_lgd_code=ben.village_lgd_code,
                dob_year=delivery_dt.year,
            )
        )
        await apply_rls_context(db, principal)
        db.add(
            MotherChildLink(
                link_id=f"MCL-{uuid4().hex[:12].upper()}",
                mother_pseudonym_id=pseudonym_id,
                child_pseudonym_id=baby_pid,
                link_source="DELIVERY_TRANSITION",
                linked_by=principal.user_id,
            )
        )
        db.add(
            BirthRecord(
                birth_id=f"BR-{uuid4().hex[:12].upper()}",
                mother_pseudonym_id=pseudonym_id,
                child_pseudonym_id=baby_pid,
                awc_id=ben.awc_id,
                delivery_date=delivery_dt,
                birth_weight_kg=req.birth_weight_kg or 2.8,
            )
        )

    await log_audit_event(
        db,
        actor_id=principal.user_id,
        action="BENEFICIARY_MOVED_TO_LACTATING",
        target_id=pseudonym_id,
        payload={
            "delivery_date": delivery_dt.isoformat(),
            "baby_pseudonym_id": baby_pid,
        },
    )
    await db.commit()
    return MoveToLactatingResponse(
        mother_pseudonym_id=pseudonym_id,
        beneficiary_type=ben.beneficiary_type,
        lactating_since=delivery_dt,
        baby_pseudonym_id=baby_pid or ben.baby_pseudonym_id,
        maternal_status="LACTATING",
    )


async def migrate_beneficiary(
    db: AsyncSession,
    principal: Principal,
    pseudonym_id: str,
    req: MigrateBeneficiaryRequest,
) -> MigrateBeneficiaryResponse:
    await apply_rls_context(db, principal)
    ben = await db.scalar(
        select(Beneficiary).where(
            Beneficiary.pseudonym_id == pseudonym_id,
            Beneficiary.deleted_at.is_(None),
        )
    )
    if ben is None:
        raise HTTPException(status_code=404, detail="Beneficiary not found")

    if req.direction == "OUT":
        ben.migration_status = "MIGRATED_OUT"
    else:
        target_awc = (req.target_awc_id or principal.awc_id or ben.awc_id).strip()
        ben.awc_id = target_awc
        if req.target_sector_id or principal.sector_id:
            ben.sector_id = req.target_sector_id or principal.sector_id or ben.sector_id
        if req.target_block_id or principal.block_id:
            ben.block_id = req.target_block_id or principal.block_id or ben.block_id
        if req.target_district_id or principal.district_id:
            ben.district_id = req.target_district_id or principal.district_id or ben.district_id
        ben.migration_status = "ACTIVE"

    await log_audit_event(
        db,
        actor_id=principal.user_id,
        action=f"BENEFICIARY_MIGRATED_{req.direction}",
        target_id=pseudonym_id,
        payload={
            "direction": req.direction,
            "awc_id": ben.awc_id,
            "migration_status": ben.migration_status,
            "destination_notes": req.destination_notes,
        },
    )
    await db.commit()
    return MigrateBeneficiaryResponse(
        pseudonym_id=ben.pseudonym_id,
        direction=req.direction,
        awc_id=ben.awc_id,
        migration_status=ben.migration_status,
    )


async def list_category_changes(
    db: AsyncSession,
    principal: Principal,
) -> list[CategoryChangeItem]:
    await apply_rls_context(db, principal)
    today = get_now().date()
    stmt = _scope_beneficiary_query(
        select(Beneficiary).where(
            Beneficiary.beneficiary_type == "CHILD",
            Beneficiary.status == "ACTIVE",
            Beneficiary.deleted_at.is_(None),
        ),
        principal,
    )
    rows = (await db.scalars(stmt)).all()
    items: list[CategoryChangeItem] = []
    for b in rows:
        age_days = (today - b.dob).days
        age_months = int(age_days / 30.4375)
        # Approaching or crossing 6m (~183d), 36m (~1096d), 72m (~2192d) within +/- 30 days
        boundaries = [
            (183, "0-6m", "6m-3y"),
            (1096, "6m-3y", "3-6y"),
            (2192, "3-6y", ">6y"),
        ]
        for b_days, cur_band, next_band in boundaries:
            diff = b_days - age_days
            if -30 <= diff <= 30:
                items.append(
                    CategoryChangeItem(
                        pseudonym_id=b.pseudonym_id,
                        awc_id=b.awc_id,
                        dob=b.dob,
                        age_months=age_months,
                        current_band=cur_band,
                        upcoming_band=next_band,
                        days_to_transition=diff,
                    )
                )
                break
    return items


async def list_tenure_records(
    db: AsyncSession,
    principal: Principal,
) -> list[TenureRecordItem]:
    await apply_rls_context(db, principal)
    today = get_now().date()
    stmt = _scope_beneficiary_query(
        select(Beneficiary).where(Beneficiary.deleted_at.is_(None)),
        principal,
    )
    rows = (await db.scalars(stmt)).all()
    items: list[TenureRecordItem] = []
    for b in rows:
        age_days = (today - b.dob).days
        age_months = int(age_days / 30.4375)
        aged_out = b.beneficiary_type == "CHILD" and age_days > 2192
        migrated_out = b.migration_status == "MIGRATED_OUT"
        inactive = b.status != "ACTIVE"
        if aged_out or migrated_out or inactive:
            reason = (
                "AGED_OUT"
                if aged_out
                else ("MIGRATED_OUT" if migrated_out else f"STATUS_{b.status}")
            )
            items.append(
                TenureRecordItem(
                    pseudonym_id=b.pseudonym_id,
                    awc_id=b.awc_id,
                    beneficiary_type=b.beneficiary_type,
                    status=b.status,
                    migration_status=b.migration_status,
                    dob=b.dob,
                    age_months=age_months,
                    reason=reason,
                )
            )
    return items
