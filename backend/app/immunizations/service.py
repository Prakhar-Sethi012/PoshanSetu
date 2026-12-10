from calendar import monthrange
from datetime import date, timedelta
from typing import Any
from uuid import uuid4

from fastapi import HTTPException
from sqlalchemy import select, text
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.cdpo.models import AwcDirectory
from app.identity.models import Beneficiary
from app.clinical.models import MaternalProfile
from app.immunizations.models import ImmunizationRecord
from app.immunizations.schemas import ImmunizationRecordWrite
from app.shared.audit_stub import log_audit_event
from app.shared.auth_stub import (
    Principal,
    apply_rls_context,
    set_system_rls_context,
)
from app.shared.clock import get_now
from app.shared.enums import Role

_CHILD_SCHEDULE = (
    ("BCG", 1, 0, "birth"),
    ("OPV_0", 1, 0, "birth"),
    ("HEP_B_BIRTH", 1, 0, "birth"),
    ("OPV_1", 1, 42, "6 weeks"),
    ("PENTA_1", 1, 42, "6 weeks"),
    ("ROTA_1", 1, 42, "6 weeks"),
    ("IPV_1", 1, 42, "6 weeks"),
    ("PENTA_2", 2, 70, "10 weeks"),
    ("ROTA_2", 2, 70, "10 weeks"),
    ("PENTA_3", 3, 98, "14 weeks"),
    ("IPV_2", 2, 98, "14 weeks"),
    ("MR_1", 1, 0, "9 months"),
    ("MR_2", 2, 0, "16–24 months"),
    ("DPT_BOOSTER", 1, 0, "16–24 months"),
)
_STAFF_ROLES = (Role.AWW, Role.ASHA, Role.PHC_MO, Role.SUPERVISOR, Role.CDPO)
_READ_ROLES = (*_STAFF_ROLES, Role.BENEFICIARY)


def _add_months(value: date, months: int) -> date:
    month_index = value.month - 1 + months
    year = value.year + month_index // 12
    month = month_index % 12 + 1
    day = min(value.day, monthrange(year, month)[1])
    return date(year, month, day)


def schedule_defaults() -> list[dict[str, Any]]:
    defaults = [
        {
            "vaccine_code": vaccine_code,
            "dose_number": dose_number,
            "milestone": milestone,
        }
        for vaccine_code, dose_number, _days, milestone in _CHILD_SCHEDULE
    ]
    defaults.extend(
        [
            {"vaccine_code": "TD_1", "dose_number": 1, "milestone": "pregnancy"},
            {"vaccine_code": "TD_2", "dose_number": 2, "milestone": "4 weeks after TD_1"},
        ]
    )
    return defaults


async def _get_authorized_beneficiary(
    db: AsyncSession, principal: Principal, pseudonym_id: str
) -> Beneficiary:
    if principal.role not in _READ_ROLES:
        raise HTTPException(status_code=403, detail="ROLE_NOT_ALLOWED")

    await set_system_rls_context(db)
    if principal.role == Role.BENEFICIARY:
        linked = await db.scalar(
            text(
                """
                SELECT EXISTS (
                    SELECT 1 FROM clinical_core.household_members
                    WHERE account_id = :account_id AND pseudonym_id = :pseudonym_id
                )
                """
            ),
            {"account_id": principal.user_id, "pseudonym_id": pseudonym_id},
        )
        if not linked:
            await apply_rls_context(db, principal)
            raise HTTPException(status_code=404, detail="BENEFICIARY_NOT_FOUND")

    beneficiary = await db.scalar(
        select(Beneficiary).where(
            Beneficiary.pseudonym_id == pseudonym_id,
            Beneficiary.deleted_at.is_(None),
        )
    )
    if beneficiary is None:
        await apply_rls_context(db, principal)
        raise HTTPException(status_code=404, detail="BENEFICIARY_NOT_FOUND")
    if principal.role == Role.BENEFICIARY:
        await apply_rls_context(db, principal)
        return beneficiary

    in_scope = False
    if principal.role == Role.AWW:
        in_scope = bool(principal.awc_id and beneficiary.awc_id == principal.awc_id)
    elif principal.role == Role.ASHA:
        in_scope = bool(
            (principal.village_lgd_code and beneficiary.village_lgd_code == principal.village_lgd_code)
            or (principal.awc_id and beneficiary.awc_id == principal.awc_id)
        )
    elif principal.role == Role.SUPERVISOR:
        in_scope = bool(principal.sector_id and beneficiary.sector_id == principal.sector_id)
    elif principal.role == Role.CDPO:
        in_scope = bool(principal.block_id and beneficiary.block_id == principal.block_id)
    elif principal.role == Role.PHC_MO and principal.phc_id:
        awc_phc_id = await db.scalar(
            select(AwcDirectory.phc_id).where(AwcDirectory.awc_id == beneficiary.awc_id)
        )
        in_scope = awc_phc_id == principal.phc_id
    await apply_rls_context(db, principal)
    if not in_scope:
        raise HTTPException(status_code=404, detail="BENEFICIARY_NOT_FOUND")
    return beneficiary


def _record_data(record: ImmunizationRecord, today: date) -> dict[str, Any]:
    is_overdue = record.status == "DUE" and record.due_date < today
    return {
        "immunization_id": record.immunization_id,
        "pseudonym_id": record.pseudonym_id,
        "awc_id": record.awc_id,
        "vaccine_code": record.vaccine_code,
        "dose_number": record.dose_number,
        "due_date": record.due_date,
        "administered_date": record.administered_date,
        "status": record.status,
        "facility_or_awc_id": record.facility_or_awc_id,
        "batch_number": record.batch_number,
        "source": record.source,
        "recorded_by": record.recorded_by,
        "recorded_role": record.recorded_role,
        "notes": record.notes,
        "is_overdue": is_overdue,
    }


def _due_date_for(
    vaccine_code: str,
    dose_number: int,
    beneficiary: Beneficiary,
    maternal_profile: MaternalProfile | None = None,
) -> date:
    if vaccine_code in {"TD_1", "TD_2"}:
        if maternal_profile is None:
            raise HTTPException(status_code=422, detail="TD doses require a pregnant beneficiary")
        pregnancy_start = maternal_profile.lmp_date or get_now().date()
        return pregnancy_start + timedelta(days=84 if vaccine_code == "TD_1" else 112)
    for code, dose, days, milestone in _CHILD_SCHEDULE:
        if code != vaccine_code or dose != dose_number:
            continue
        if milestone == "9 months":
            return _add_months(beneficiary.dob, 9)
        if milestone == "16–24 months":
            return _add_months(beneficiary.dob, 16)
        return beneficiary.dob + timedelta(days=days)
    return get_now().date()


async def seed_schedule(
    db: AsyncSession, principal: Principal, pseudonym_id: str
) -> dict[str, Any]:
    if principal.role not in _STAFF_ROLES:
        raise HTTPException(status_code=403, detail="ROLE_NOT_ALLOWED")
    beneficiary = await _get_authorized_beneficiary(db, principal, pseudonym_id)
    profile = await db.scalar(
        select(MaternalProfile).where(
            MaternalProfile.mother_pseudonym_id == pseudonym_id
        )
    )
    if beneficiary.beneficiary_type == "CHILD":
        schedule = [
            (vaccine_code, dose_number, _due_date_for(vaccine_code, dose_number, beneficiary))
            for vaccine_code, dose_number, _days, _milestone in _CHILD_SCHEDULE
        ]
    elif profile is not None and profile.status == "PREGNANT":
        schedule = [
            ("TD_1", 1, _due_date_for("TD_1", 1, beneficiary, profile)),
            ("TD_2", 2, _due_date_for("TD_2", 2, beneficiary, profile)),
        ]
    else:
        raise HTTPException(
            status_code=422,
            detail="UIP schedule seeding requires an active child or pregnant beneficiary",
        )

    inserted = 0
    for vaccine_code, dose_number, due_date in schedule:
        statement = pg_insert(ImmunizationRecord).values(
            immunization_id=uuid4().hex,
            pseudonym_id=pseudonym_id,
            awc_id=beneficiary.awc_id,
            vaccine_code=vaccine_code,
            dose_number=dose_number,
            due_date=due_date,
            status="DUE",
            source="MANUAL",
        )
        result = await db.execute(
            statement.on_conflict_do_nothing(
                constraint="uq_immunization_records_pseudonym_vaccine_dose"
            )
        )
        inserted += max(result.rowcount or 0, 0)
    await log_audit_event(
        db,
        principal.user_id,
        "IMMUNIZATION_SCHEDULE_SEEDED",
        pseudonym_id,
        {"created_records": inserted},
    )
    await db.commit()
    return {"pseudonym_id": pseudonym_id, "created_records": inserted}


async def beneficiary_records(
    db: AsyncSession, principal: Principal, pseudonym_id: str
) -> dict[str, Any]:
    await _get_authorized_beneficiary(db, principal, pseudonym_id)
    records = list(
        (
            await db.scalars(
                select(ImmunizationRecord)
                .where(ImmunizationRecord.pseudonym_id == pseudonym_id)
                .order_by(ImmunizationRecord.due_date, ImmunizationRecord.vaccine_code)
            )
        ).all()
    )
    today = get_now().date()
    serialized = [_record_data(record, today) for record in records]
    return {
        "pseudonym_id": pseudonym_id,
        "records": serialized,
        "summary": {
            "administered": sum(record.status == "ADMINISTERED" for record in records),
            "due": sum(record.status == "DUE" for record in records),
            "overdue": sum(
                record.status == "DUE" and record.due_date < today for record in records
            ),
        },
    }


def _jurisdiction_filter(principal: Principal):
    if principal.role == Role.AWW:
        if not principal.awc_id:
            raise HTTPException(status_code=403, detail="AWC scope is required")
        return Beneficiary.awc_id == principal.awc_id
    if principal.role == Role.ASHA:
        if not principal.village_lgd_code:
            raise HTTPException(status_code=403, detail="Village scope is required")
        return Beneficiary.village_lgd_code == principal.village_lgd_code
    if principal.role == Role.SUPERVISOR:
        if not principal.sector_id:
            raise HTTPException(status_code=403, detail="Sector scope is required")
        return Beneficiary.sector_id == principal.sector_id
    if principal.role == Role.PHC_MO:
        if not principal.phc_id:
            raise HTTPException(status_code=403, detail="PHC scope is required")
        return Beneficiary.awc_id.in_(
            select(AwcDirectory.awc_id).where(AwcDirectory.phc_id == principal.phc_id)
        )
    if principal.role == Role.CDPO:
        if not principal.block_id:
            raise HTTPException(status_code=403, detail="Block scope is required")
        return Beneficiary.block_id == principal.block_id
    raise HTTPException(status_code=403, detail="ROLE_NOT_ALLOWED")


async def due_records(
    db: AsyncSession,
    principal: Principal,
    awc_id: str | None,
    days_ahead: int,
) -> list[dict[str, Any]]:
    if principal.role not in _STAFF_ROLES:
        raise HTTPException(status_code=403, detail="ROLE_NOT_ALLOWED")
    today = get_now().date()
    stmt = (
        select(ImmunizationRecord)
        .join(Beneficiary, Beneficiary.pseudonym_id == ImmunizationRecord.pseudonym_id)
        .where(
            _jurisdiction_filter(principal),
            ImmunizationRecord.status == "DUE",
            ImmunizationRecord.due_date <= today + timedelta(days=days_ahead),
        )
    )
    if awc_id:
        stmt = stmt.where(ImmunizationRecord.awc_id == awc_id)
    records = list(
        (
            await db.scalars(
                stmt.order_by(ImmunizationRecord.due_date, ImmunizationRecord.awc_id)
                .limit(1000)
            )
        ).all()
    )
    return [_record_data(record, today) for record in records]


async def upsert_record(
    db: AsyncSession,
    principal: Principal,
    request: ImmunizationRecordWrite,
) -> dict[str, Any]:
    if principal.role not in _STAFF_ROLES:
        raise HTTPException(status_code=403, detail="ROLE_NOT_ALLOWED")
    beneficiary = await _get_authorized_beneficiary(db, principal, request.pseudonym_id)
    profile = None
    if request.vaccine_code in {"TD_1", "TD_2"}:
        profile = await db.scalar(
            select(MaternalProfile).where(
                MaternalProfile.mother_pseudonym_id == request.pseudonym_id
            )
        )
        if profile is None or profile.status != "PREGNANT":
            raise HTTPException(status_code=422, detail="TD doses require a pregnant beneficiary")
    due_date = request.due_date or _due_date_for(
        request.vaccine_code, request.dose_number, beneficiary, profile
    )
    administered_date = request.administered_date
    if request.status == "ADMINISTERED" and administered_date is None:
        administered_date = get_now().date()
    values = {
        "immunization_id": uuid4().hex,
        "pseudonym_id": request.pseudonym_id,
        "awc_id": beneficiary.awc_id,
        "vaccine_code": request.vaccine_code,
        "dose_number": request.dose_number,
        "due_date": due_date,
        "administered_date": administered_date,
        "status": request.status,
        "facility_or_awc_id": request.facility_or_awc_id or beneficiary.awc_id,
        "batch_number": request.batch_number,
        "source": "MANUAL",
        "recorded_by": principal.user_id,
        "recorded_role": principal.role.value,
        "notes": request.notes,
    }
    statement = pg_insert(ImmunizationRecord).values(**values)
    await db.execute(
        statement.on_conflict_do_update(
            constraint="uq_immunization_records_pseudonym_vaccine_dose",
            set_={
                "awc_id": statement.excluded.awc_id,
                "due_date": statement.excluded.due_date,
                "administered_date": statement.excluded.administered_date,
                "status": statement.excluded.status,
                "facility_or_awc_id": statement.excluded.facility_or_awc_id,
                "batch_number": statement.excluded.batch_number,
                "source": statement.excluded.source,
                "recorded_by": statement.excluded.recorded_by,
                "recorded_role": statement.excluded.recorded_role,
                "notes": statement.excluded.notes,
                "updated_at": get_now(),
            },
        )
    )
    await log_audit_event(
        db,
        principal.user_id,
        "IMMUNIZATION_RECORD_UPSERTED",
        request.pseudonym_id,
        {
            "vaccine_code": request.vaccine_code,
            "dose_number": request.dose_number,
            "status": request.status,
        },
    )
    await db.commit()
    record = await db.scalar(
        select(ImmunizationRecord).where(
            ImmunizationRecord.pseudonym_id == request.pseudonym_id,
            ImmunizationRecord.vaccine_code == request.vaccine_code,
            ImmunizationRecord.dose_number == request.dose_number,
        )
    )
    if record is None:
        raise RuntimeError("Immunization upsert did not persist a record")
    return _record_data(record, get_now().date())
