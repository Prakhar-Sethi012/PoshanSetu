from datetime import date, timedelta
from uuid import uuid4

from fastapi import HTTPException
from sqlalchemy import and_, func, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.aww.models import (
    AdolescentAssessment,
    AwcDailyStatus,
    AwcDailyTrack,
    HomeVisit,
)
from app.aww.schemas import (
    AdolescentAssessmentCreateRequest,
    AdolescentAssessmentResponse,
    AdolescentRegisterRequest,
    AwwRegistrationDecisionRequest,
    AwwRegistrationRequestItem,
    CentreStatusRequest,
    CentreStatusResponse,
    DailyTrackBatchRequest,
    DailyTrackChildRow,
    DailyTrackResponse,
    HomeVisitCreateRequest,
    HomeVisitResponse,
    WomanAdolescentRecord,
    WomanRegisterRequest,
)
from app.beneficiary.models import FamilyRegistrationRequest, HouseholdMember
from app.cdpo.models import AwcDirectory
from app.handovers.models import ChildQrCard
from app.handovers.qr import verify_qr_payload
from app.identity.models import (
    Beneficiary,
    BeneficiaryPii,
    GuardianContact,
    MaternalProfile,
)
from app.identity.service import mint_keyed_pseudonym
from app.shared.audit_stub import log_audit_event
from app.shared.auth_stub import Principal, apply_rls_context, set_system_rls_context
from app.shared.clock import get_now
from app.identity.crypto import decrypt_pii, encrypt_pii
from app.shared.enums import QrPayloadType, Role


def _resolve_awc_id(principal: Principal, requested_awc_id: str | None = None) -> str:
    if principal.role == Role.ASHA:
        if not principal.awc_id:
            raise HTTPException(status_code=403, detail="Cross-AWC access denied")
        req_awc = requested_awc_id.strip() if requested_awc_id else None
        if req_awc and req_awc != principal.awc_id:
            raise HTTPException(status_code=403, detail="Cross-AWC access denied")
        return principal.awc_id

    awc_id = (requested_awc_id or principal.awc_id or "AWC-GDC-001").strip()
    if principal.awc_id and awc_id != principal.awc_id:
        raise HTTPException(status_code=403, detail="Cross-AWC access denied")
    return awc_id


async def _resolve_asha_home_visit_awcs(
    db: AsyncSession,
    principal: Principal,
    requested_awc_id: str | None = None,
) -> list[str]:
    """Resolve explicit AWC scope for ASHA home visits without fallback defaults."""
    req_awc = requested_awc_id.strip() if requested_awc_id else None
    if principal.awc_id:
        if req_awc and req_awc != principal.awc_id:
            raise HTTPException(status_code=403, detail="Cross-AWC access denied")
        return [principal.awc_id]

    if not principal.village_lgd_code and not principal.sector_id:
        raise HTTPException(status_code=403, detail="ASHA geographic scope is not configured")

    stmt = select(AwcDirectory.awc_id)
    if principal.village_lgd_code:
        stmt = stmt.where(AwcDirectory.village_lgd_code == principal.village_lgd_code)
    elif principal.sector_id:
        stmt = stmt.where(AwcDirectory.sector_id == principal.sector_id)
    if principal.block_id:
        stmt = stmt.where(AwcDirectory.block_id == principal.block_id)
    if principal.district_id:
        stmt = stmt.where(AwcDirectory.district_id == principal.district_id)

    await set_system_rls_context(db)
    try:
        allowed_awcs = sorted(set((await db.scalars(stmt)).all()))
    finally:
        await apply_rls_context(db, principal)

    if req_awc:
        if req_awc not in allowed_awcs:
            raise HTTPException(status_code=403, detail="Cross-AWC access denied")
        return [req_awc]
    return allowed_awcs


def _beneficiary_in_asha_scope(
    principal: Principal,
    ben: Beneficiary,
    allowed_awcs: list[str],
) -> bool:
    if principal.awc_id:
        return ben.awc_id == principal.awc_id
    if principal.village_lgd_code and ben.village_lgd_code != principal.village_lgd_code:
        return False
    if principal.sector_id and ben.sector_id != principal.sector_id:
        return False
    if principal.block_id and ben.block_id != principal.block_id:
        return False
    if principal.district_id and ben.district_id != principal.district_id:
        return False
    if allowed_awcs:
        return ben.awc_id in allowed_awcs
    return bool(principal.village_lgd_code or principal.sector_id)


def _to_centre_status(row: AwcDailyStatus) -> CentreStatusResponse:
    return CentreStatusResponse(
        status_id=row.status_id,
        awc_id=row.awc_id,
        session_date=row.session_date,
        is_open=row.is_open,
        photo_media_id=row.photo_media_id,
        gps_lat=row.gps_lat,
        gps_lon=row.gps_lon,
        recorded_by=row.recorded_by,
        recorded_at=row.recorded_at,
    )


def _to_home_visit(row: HomeVisit) -> HomeVisitResponse:
    return HomeVisitResponse(
        visit_id=row.visit_id,
        case_id=row.case_id,
        pseudonym_id=row.pseudonym_id,
        awc_id=row.awc_id,
        actor_user_id=row.actor_user_id,
        visited_at=row.visited_at,
        checklist_json=dict(row.checklist_json or {}),
        photo_media_id=row.photo_media_id,
        gps_lat=row.gps_lat,
        gps_lon=row.gps_lon,
        notes=row.notes,
        created_at=row.created_at,
    )


class AwwService:
    """Service layer for AWW daily operations, home visits, women, and adolescents."""

    async def get_centre_status(
        self,
        db: AsyncSession,
        principal: Principal,
        session_date: date | None = None,
        awc_id: str | None = None,
    ) -> CentreStatusResponse | None:
        await apply_rls_context(db, principal)
        target_awc = _resolve_awc_id(principal, awc_id)
        target_date = session_date or get_now().date()
        row = await db.scalar(
            select(AwcDailyStatus).where(
                AwcDailyStatus.awc_id == target_awc,
                AwcDailyStatus.session_date == target_date,
            )
        )
        return _to_centre_status(row) if row is not None else None

    async def record_centre_status(
        self,
        db: AsyncSession,
        principal: Principal,
        req: CentreStatusRequest,
    ) -> CentreStatusResponse:
        if not (req.photo_media_id and req.photo_media_id.strip()):
            raise HTTPException(
                status_code=400,
                detail="photo_media_id is required to open/close centre",
                headers={"X-Error-Code": "PHOTO_REQUIRED"},
            )
        await apply_rls_context(db, principal)
        target_awc = _resolve_awc_id(principal)
        target_date = req.session_date or get_now().date()

        existing = await db.scalar(
            select(AwcDailyStatus).where(
                AwcDailyStatus.awc_id == target_awc,
                AwcDailyStatus.session_date == target_date,
            )
        )
        if existing is not None:
            if (
                existing.is_open == req.is_open
                and existing.photo_media_id == req.photo_media_id.strip()
            ):
                return _to_centre_status(existing)
            raise HTTPException(
                status_code=409,
                detail="Centre status is already locked for this date",
                headers={"X-Error-Code": "ALREADY_LOCKED"},
            )

        row = AwcDailyStatus(
            status_id=f"AST-{uuid4().hex[:12].upper()}",
            awc_id=target_awc,
            session_date=target_date,
            is_open=req.is_open,
            photo_media_id=req.photo_media_id.strip(),
            gps_lat=req.gps_lat,
            gps_lon=req.gps_lon,
            recorded_by=principal.user_id,
        )
        db.add(row)
        await log_audit_event(
            db,
            actor_id=principal.user_id,
            action="AWC_CENTRE_STATUS_RECORDED",
            target_id=row.status_id,
            payload={
                "awc_id": target_awc,
                "session_date": target_date.isoformat(),
                "is_open": req.is_open,
            },
        )
        await db.commit()
        await db.refresh(row)
        return _to_centre_status(row)

    async def get_daily_track(
        self,
        db: AsyncSession,
        principal: Principal,
        track_date: date | None = None,
        awc_id: str | None = None,
    ) -> DailyTrackResponse:
        await apply_rls_context(db, principal)
        now = get_now()
        today = now.date()
        target_date = track_date or today
        target_awc = _resolve_awc_id(principal, awc_id)

        status_row = await db.scalar(
            select(AwcDailyStatus).where(
                AwcDailyStatus.awc_id == target_awc,
                AwcDailyStatus.session_date == target_date,
            )
        )
        is_centre_open = bool(status_row and status_row.is_open)
        is_past_locked = target_date < today

        # Active children aged 36-72 months at target_date
        min_dob = target_date - timedelta(days=int(72 * 30.4375))
        max_dob = target_date - timedelta(days=int(36 * 30.4375))
        children_rows = (
            await db.scalars(
                select(Beneficiary).where(
                    Beneficiary.awc_id == target_awc,
                    Beneficiary.beneficiary_type == "CHILD",
                    Beneficiary.status == "ACTIVE",
                    Beneficiary.deleted_at.is_(None),
                    Beneficiary.dob >= min_dob,
                    Beneficiary.dob <= max_dob,
                )
            )
        ).all()

        pids = [b.pseudonym_id for b in children_rows]
        tracks_by_pid: dict[str, AwcDailyTrack] = {}
        pii_by_pid: dict[str, BeneficiaryPii] = {}
        if pids:
            track_rows = (
                await db.scalars(
                    select(AwcDailyTrack).where(
                        AwcDailyTrack.awc_id == target_awc,
                        AwcDailyTrack.track_date == target_date,
                        AwcDailyTrack.pseudonym_id.in_(pids),
                    )
                )
            ).all()
            tracks_by_pid = {t.pseudonym_id: t for t in track_rows}

            await set_system_rls_context(db)
            pii_rows = (
                await db.scalars(
                    select(BeneficiaryPii).where(BeneficiaryPii.pseudonym_id.in_(pids))
                )
            ).all()
            pii_by_pid = {p.pseudonym_id: p for p in pii_rows}

        result_rows: list[DailyTrackChildRow] = []
        for b in children_rows:
            pii = pii_by_pid.get(b.pseudonym_id)
            name = decrypt_pii(pii.child_name_enc) if pii else b.pseudonym_id
            trk = tracks_by_pid.get(b.pseudonym_id)
            result_rows.append(
                DailyTrackChildRow(
                    pseudonym_id=b.pseudonym_id,
                    child_name=name,
                    dob=b.dob,
                    sex=b.sex,
                    attendance=trk.attendance if trk else False,
                    morning_snack=trk.morning_snack if trk else False,
                    hot_cooked_meal=trk.hot_cooked_meal if trk else False,
                    verified_by=trk.verified_by if trk else None,
                    updated_at=trk.updated_at if trk else None,
                )
            )

        return DailyTrackResponse(
            date=target_date,
            awc_id=target_awc,
            is_centre_open=is_centre_open,
            is_past_locked=is_past_locked,
            children=result_rows,
        )

    async def upsert_daily_track(
        self,
        db: AsyncSession,
        principal: Principal,
        req: DailyTrackBatchRequest,
    ) -> DailyTrackResponse:
        await apply_rls_context(db, principal)
        now = get_now()
        today = now.date()
        target_date = req.track_date or today
        target_awc = _resolve_awc_id(principal)

        if target_date < today:
            raise HTTPException(
                status_code=409,
                detail="Cannot modify daily track for past dates",
                headers={"X-Error-Code": "PAST_DATE_LOCKED"},
            )

        status_row = await db.scalar(
            select(AwcDailyStatus).where(
                AwcDailyStatus.awc_id == target_awc,
                AwcDailyStatus.session_date == target_date,
            )
        )
        if status_row is None or not status_row.is_open:
            raise HTTPException(
                status_code=409,
                detail="Centre must be marked open before recording daily track",
                headers={"X-Error-Code": "CENTRE_CLOSED"},
            )

        for item in req.items:
            if item.verified_by == "CARD":
                parsed = await verify_qr_payload(
                    item.qr_payload or "",
                    expected_type=QrPayloadType.CHILD_CARD,
                    db=db,
                    actor_id=principal.user_id,
                    now=now,
                )
                if parsed.pseudonym_id != item.pseudonym_id:
                    raise HTTPException(
                        status_code=409,
                        detail="Scanned QR card belongs to a different child",
                        headers={"X-Error-Code": "QR_CHILD_MISMATCH"},
                    )
                cards = (
                    await db.scalars(
                        select(ChildQrCard).where(
                            ChildQrCard.pseudonym_id == item.pseudonym_id
                        )
                    )
                ).all()
                if cards:
                    matched = [
                        c for c in cards if c.qr_sig8.upper() == parsed.sig8.upper()
                    ]
                    if any(c.status != "ACTIVE" for c in matched) or (
                        not matched and any(c.status == "ACTIVE" for c in cards)
                    ):
                        raise HTTPException(
                            status_code=409,
                            detail="Child QR card is revoked or superseded",
                            headers={"X-Error-Code": "QR_CARD_REVOKED"},
                        )

            existing = await db.scalar(
                select(AwcDailyTrack).where(
                    AwcDailyTrack.awc_id == target_awc,
                    AwcDailyTrack.pseudonym_id == item.pseudonym_id,
                    AwcDailyTrack.track_date == target_date,
                )
            )
            if existing is None:
                db.add(
                    AwcDailyTrack(
                        track_id=f"TRK-{uuid4().hex[:12].upper()}",
                        awc_id=target_awc,
                        pseudonym_id=item.pseudonym_id,
                        track_date=target_date,
                        verified_by=item.verified_by,
                        attendance=item.attendance,
                        morning_snack=item.morning_snack,
                        hot_cooked_meal=item.hot_cooked_meal,
                        updated_by=principal.user_id,
                        updated_at=now,
                    )
                )
            else:
                existing.verified_by = item.verified_by
                # Option A lock: a saved Yes stays locked Yes; saved No can update to Yes.
                existing.attendance = existing.attendance or item.attendance
                existing.morning_snack = existing.morning_snack or item.morning_snack
                existing.hot_cooked_meal = existing.hot_cooked_meal or item.hot_cooked_meal
                existing.updated_by = principal.user_id
                existing.updated_at = now

        await log_audit_event(
            db,
            actor_id=principal.user_id,
            action="AWC_DAILY_TRACK_UPDATED",
            target_id=f"{target_awc}:{target_date.isoformat()}",
            payload={"count": len(req.items), "track_date": target_date.isoformat()},
        )
        await db.commit()
        return await self.get_daily_track(db, principal, track_date=target_date, awc_id=target_awc)

    async def list_home_visits(
        self,
        db: AsyncSession,
        principal: Principal,
        pseudonym_id: str | None = None,
        case_id: str | None = None,
        awc_id: str | None = None,
    ) -> list[HomeVisitResponse]:
        await apply_rls_context(db, principal)
        if principal.role == Role.ASHA:
            allowed_awcs = await _resolve_asha_home_visit_awcs(
                db, principal, requested_awc_id=awc_id
            )
            stmt = select(HomeVisit).where(HomeVisit.awc_id.in_(allowed_awcs))
        else:
            target_awc = _resolve_awc_id(principal, awc_id)
            stmt = select(HomeVisit).where(HomeVisit.awc_id == target_awc)
        if pseudonym_id:
            stmt = stmt.where(HomeVisit.pseudonym_id == pseudonym_id)
        if case_id:
            stmt = stmt.where(HomeVisit.case_id == case_id)
        rows = (await db.scalars(stmt.order_by(HomeVisit.visited_at.desc()).limit(100))).all()
        return [_to_home_visit(r) for r in rows]

    async def create_home_visit(
        self,
        db: AsyncSession,
        principal: Principal,
        req: HomeVisitCreateRequest,
    ) -> HomeVisitResponse:
        if len(req.checklist_json) < 4 or not all(bool(v) for v in req.checklist_json.values()):
            raise HTTPException(
                status_code=400,
                detail="All 4 home-visit checklist items must be completed",
                headers={"X-Error-Code": "CHECKLIST_INCOMPLETE"},
            )
        await apply_rls_context(db, principal)
        now = get_now()
        asha_allowed_awcs: list[str] = []
        target_awc: str | None = None
        if principal.role == Role.ASHA:
            asha_allowed_awcs = await _resolve_asha_home_visit_awcs(db, principal)
        else:
            target_awc = _resolve_awc_id(principal)

        ben = await db.scalar(
            select(Beneficiary).where(Beneficiary.pseudonym_id == req.pseudonym_id)
        )
        scope_label = principal.awc_id or principal.village_lgd_code or principal.sector_id or "assigned scope"
        if ben is None:
            if principal.role in {Role.AWW, Role.ASHA} and (
                principal.awc_id or principal.village_lgd_code or principal.sector_id
            ):
                await set_system_rls_context(db)
                other_ben = await db.scalar(
                    select(Beneficiary).where(
                        Beneficiary.pseudonym_id == req.pseudonym_id,
                        Beneficiary.deleted_at.is_(None),
                    )
                )
                await apply_rls_context(db, principal)
                if other_ben is not None:
                    raise HTTPException(
                        status_code=403,
                        detail=f"This child is registered at {other_ben.awc_id}, not your assigned centre ({scope_label}).",
                    )
            raise HTTPException(status_code=404, detail="Beneficiary not found")
        if principal.role == Role.AWW and principal.awc_id and ben.awc_id != principal.awc_id:
            raise HTTPException(
                status_code=403,
                detail=f"This child is registered at {ben.awc_id}, not your assigned centre ({principal.awc_id}).",
            )
        if principal.role == Role.ASHA and not _beneficiary_in_asha_scope(
            principal, ben, asha_allowed_awcs
        ):
            raise HTTPException(
                status_code=403,
                detail=f"This child is registered at {ben.awc_id}, not your assigned centre ({scope_label}).",
            )

        visit = HomeVisit(
            visit_id=f"HV-{uuid4().hex[:12].upper()}",
            case_id=req.case_id,
            pseudonym_id=req.pseudonym_id,
            awc_id=ben.awc_id or target_awc,
            actor_user_id=principal.user_id,
            visited_at=req.visited_at or now,
            checklist_json=dict(req.checklist_json),
            photo_media_id=req.photo_media_id,
            gps_lat=req.gps_lat,
            gps_lon=req.gps_lon,
            notes=req.notes,
        )
        db.add(visit)
        await db.flush()
        if req.weight_kg is not None:
            from app.auth.schemas import MeasurementRemeasurePayload
            from app.auth.service import SyncOutboxService

            latest_height_row = (
                await db.execute(
                    text(
                        """
                        SELECT height_cm, posture
                        FROM clinical_core.measurements
                        WHERE pseudonym_id = :pid AND quality_status = 'VALID' AND height_cm IS NOT NULL
                        ORDER BY measurement_date DESC, ingested_at DESC
                        LIMIT 1
                        """
                    ),
                    {"pid": req.pseudonym_id},
                )
            ).mappings().first()
            latest_height = float(latest_height_row["height_cm"]) if latest_height_row else None
            latest_posture = (
                str(latest_height_row["posture"])
                if latest_height_row and latest_height_row["posture"] in {"RECUMBENT", "STANDING"}
                else None
            )
            await SyncOutboxService().record_remeasure_measurement_dto(
                db,
                principal,
                MeasurementRemeasurePayload(
                    pseudonym_id=req.pseudonym_id,
                    measurement_date=(req.visited_at or now).date(),
                    weight_kg=float(req.weight_kg),
                    height_cm=latest_height,
                    posture=latest_posture,
                ),
                captured_at_utc=visit.visited_at,
            )
        await log_audit_event(
            db,
            actor_id=principal.user_id,
            action="AWW_HOME_VISIT_RECORDED",
            target_id=visit.visit_id,
            payload={"pseudonym_id": req.pseudonym_id, "case_id": req.case_id},
        )
        await db.commit()
        await db.refresh(visit)
        return _to_home_visit(visit)

    async def list_women_and_adolescents(
        self,
        db: AsyncSession,
        principal: Principal,
        category: str | None = None,
        awc_id: str | None = None,
    ) -> list[WomanAdolescentRecord]:
        await apply_rls_context(db, principal)
        target_awc = _resolve_awc_id(principal, awc_id)
        allowed_types = ("PREGNANT", "LACTATING", "ADOLESCENT")
        stmt = select(Beneficiary).where(
            Beneficiary.awc_id == target_awc,
            Beneficiary.status == "ACTIVE",
            Beneficiary.deleted_at.is_(None),
            Beneficiary.beneficiary_type.in_(
                [category.upper()] if category and category.upper() in allowed_types else allowed_types
            ),
        )
        bens = (await db.scalars(stmt.order_by(Beneficiary.created_at.desc()))).all()
        if not bens:
            return []

        pids = [b.pseudonym_id for b in bens]
        mat_rows = (
            await db.scalars(
                select(MaternalProfile).where(MaternalProfile.mother_pseudonym_id.in_(pids))
            )
        ).all()
        mat_by_pid = {m.mother_pseudonym_id: m for m in mat_rows}

        adol_rows = (
            await db.scalars(
                select(AdolescentAssessment)
                .where(AdolescentAssessment.pseudonym_id.in_(pids))
                .order_by(AdolescentAssessment.assessed_date.desc())
            )
        ).all()
        latest_adol: dict[str, AdolescentAssessment] = {}
        for a in adol_rows:
            if a.pseudonym_id not in latest_adol:
                latest_adol[a.pseudonym_id] = a

        await set_system_rls_context(db)
        pii_rows = (
            await db.scalars(
                select(BeneficiaryPii).where(BeneficiaryPii.pseudonym_id.in_(pids))
            )
        ).all()
        pii_by_pid = {p.pseudonym_id: p for p in pii_rows}

        records: list[WomanAdolescentRecord] = []
        for b in bens:
            pii = pii_by_pid.get(b.pseudonym_id)
            mat = mat_by_pid.get(b.pseudonym_id)
            adol = latest_adol.get(b.pseudonym_id)
            records.append(
                WomanAdolescentRecord(
                    pseudonym_id=b.pseudonym_id,
                    category=b.beneficiary_type,
                    full_name=decrypt_pii(pii.child_name_enc) if pii else b.pseudonym_id,
                    dob=b.dob,
                    awc_id=b.awc_id,
                    village_lgd_code=b.village_lgd_code,
                    status=b.status,
                    school_going_flag=b.school_going_flag,
                    gestational_week=mat.gestational_week if mat else None,
                    hb_g_dl=mat.hb_g_dl if mat else (adol.hb_g_dl if adol else None),
                    edd_date=mat.edd_date if mat else None,
                    lmp_date=mat.lmp_date if mat else None,
                    maternal_status=mat.status if mat else None,
                    latest_bmi=adol.bmi if adol else None,
                    latest_assessed_date=adol.assessed_date if adol else None,
                )
            )
        return records

    async def register_woman(
        self,
        db: AsyncSession,
        principal: Principal,
        req: WomanRegisterRequest,
    ) -> WomanAdolescentRecord:
        await apply_rls_context(db, principal)
        now = get_now()
        target_awc = _resolve_awc_id(principal)
        village = req.village_lgd_code or principal.village_lgd_code or "538401"
        sector_id = principal.sector_id or "GDC-SEC-01"
        block_id = principal.block_id or "GDC-BLK-01"
        district_id = principal.district_id or "GDC"
        src_ref = f"WOM-{uuid4().hex[:10].upper()}"
        pid = mint_keyed_pseudonym(block_id, target_awc, src_ref)

        ben = Beneficiary(
            pseudonym_id=pid,
            source_child_ref=src_ref,
            awc_id=target_awc,
            village_lgd_code=village,
            sector_id=sector_id,
            block_id=block_id,
            district_id=district_id,
            sex="F",
            dob=req.dob,
            beneficiary_type=req.category,
            status="ACTIVE",
            lactating_since=now.date() if req.category == "LACTATING" else None,
        )
        db.add(ben)
        await db.flush()

        await set_system_rls_context(db)
        db.add(
            BeneficiaryPii(
                pseudonym_id=pid,
                child_name_enc=encrypt_pii(req.full_name).encode("utf-8"),
                mother_name_enc=encrypt_pii(req.husband_or_guardian_name).encode("utf-8"),
                dob_enc=encrypt_pii(req.dob.isoformat()).encode("utf-8"),
                village_lgd_code=village,
                dob_year=req.dob.year,
            )
        )
        if req.guardian_phone:
            from app.beneficiary.linking import ensure_household_account_link

            digits = "".join(c for c in req.guardian_phone if c.isdigit())
            db.add(
                GuardianContact(
                    contact_id=f"GC-{uuid4().hex[:12].upper()}",
                    pseudonym_id=pid,
                    phone_enc=encrypt_pii(req.guardian_phone).encode("utf-8"),
                    phone_last4=digits[-4:] if len(digits) >= 4 else None,
                    preferred_locale="mr",
                )
            )
            await ensure_household_account_link(
                db,
                pseudonym_id=pid,
                category=req.category,
                guardian_phone=req.guardian_phone,
                relation="MOTHER",
                preferred_locale="mr",
                restore_principal=principal,
            )
        await apply_rls_context(db, principal)
        db.add(
            MaternalProfile(
                mother_pseudonym_id=pid,
                awc_id=target_awc,
                village_lgd_code=village,
                rch_ref_id=req.rch_ref_id,
                lmp_date=req.lmp_date,
                edd_date=req.edd_date,
                gestational_week=req.gestational_week,
                hb_g_dl=req.hb_g_dl,
                anc_weight_kg=req.anc_weight_kg,
                ifa_compliant=req.ifa_compliant,
                status=req.category,
            )
        )
        await log_audit_event(
            db,
            actor_id=principal.user_id,
            action="WOMAN_REGISTERED",
            target_id=pid,
            payload={"category": req.category, "awc_id": target_awc},
        )
        await db.commit()
        return WomanAdolescentRecord(
            pseudonym_id=pid,
            category=req.category,
            full_name=req.full_name,
            dob=req.dob,
            awc_id=target_awc,
            village_lgd_code=village,
            status="ACTIVE",
            gestational_week=req.gestational_week,
            hb_g_dl=req.hb_g_dl,
            edd_date=req.edd_date,
            lmp_date=req.lmp_date,
            maternal_status=req.category,
        )

    async def register_adolescent(
        self,
        db: AsyncSession,
        principal: Principal,
        req: AdolescentRegisterRequest,
    ) -> WomanAdolescentRecord:
        today = get_now().date()
        age_years = (today - req.dob).days / 365.25
        if age_years < 10.0 or age_years >= 20.0:
            raise HTTPException(
                status_code=422,
                detail="Adolescent girl must be between 10 and 19 years of age",
            )
        await apply_rls_context(db, principal)
        target_awc = _resolve_awc_id(principal)
        village = req.village_lgd_code or principal.village_lgd_code or "538401"
        block_id = principal.block_id or "GDC-BLK-01"
        src_ref = f"ADOL-{uuid4().hex[:10].upper()}"
        pid = mint_keyed_pseudonym(block_id, target_awc, src_ref)

        db.add(
            Beneficiary(
                pseudonym_id=pid,
                source_child_ref=src_ref,
                awc_id=target_awc,
                village_lgd_code=village,
                sector_id=principal.sector_id or "GDC-SEC-01",
                block_id=block_id,
                district_id=principal.district_id or "GDC",
                sex="F",
                dob=req.dob,
                beneficiary_type="ADOLESCENT",
                status="ACTIVE",
                school_going_flag=req.school_going_flag,
            )
        )
        await db.flush()

        await set_system_rls_context(db)
        db.add(
            BeneficiaryPii(
                pseudonym_id=pid,
                child_name_enc=encrypt_pii(req.full_name).encode("utf-8"),
                mother_name_enc=encrypt_pii(req.guardian_name).encode("utf-8"),
                dob_enc=encrypt_pii(req.dob.isoformat()).encode("utf-8"),
                village_lgd_code=village,
                dob_year=req.dob.year,
            )
        )
        if req.guardian_phone:
            from app.beneficiary.linking import ensure_household_account_link

            digits = "".join(c for c in req.guardian_phone if c.isdigit())
            db.add(
                GuardianContact(
                    contact_id=f"GC-{uuid4().hex[:12].upper()}",
                    pseudonym_id=pid,
                    phone_enc=encrypt_pii(req.guardian_phone).encode("utf-8"),
                    phone_last4=digits[-4:] if len(digits) >= 4 else None,
                    preferred_locale="mr",
                )
            )
            await ensure_household_account_link(
                db,
                pseudonym_id=pid,
                category="ADOLESCENT",
                guardian_phone=req.guardian_phone,
                relation="FAMILY",
                preferred_locale="mr",
                restore_principal=principal,
            )
        await log_audit_event(
            db,
            actor_id=principal.user_id,
            action="ADOLESCENT_REGISTERED",
            target_id=pid,
            payload={"awc_id": target_awc, "school_going_flag": req.school_going_flag},
        )
        await db.commit()
        return WomanAdolescentRecord(
            pseudonym_id=pid,
            category="ADOLESCENT",
            full_name=req.full_name,
            dob=req.dob,
            awc_id=target_awc,
            village_lgd_code=village,
            status="ACTIVE",
            school_going_flag=req.school_going_flag,
        )

    async def record_adolescent_assessment(
        self,
        db: AsyncSession,
        principal: Principal,
        pseudonym_id: str,
        req: AdolescentAssessmentCreateRequest,
    ) -> AdolescentAssessmentResponse:
        await apply_rls_context(db, principal)
        ben = await db.scalar(
            select(Beneficiary).where(
                Beneficiary.pseudonym_id == pseudonym_id,
                Beneficiary.beneficiary_type == "ADOLESCENT",
            )
        )
        if ben is None:
            raise HTTPException(status_code=404, detail="Adolescent beneficiary not found")

        bmi = round(req.weight_kg / ((req.height_cm / 100.0) ** 2), 2)
        assessed_date = req.assessed_date or get_now().date()
        row = AdolescentAssessment(
            assessment_id=f"ADOLA-{uuid4().hex[:12].upper()}",
            pseudonym_id=pseudonym_id,
            awc_id=ben.awc_id,
            assessed_date=assessed_date,
            weight_kg=req.weight_kg,
            height_cm=req.height_cm,
            bmi=bmi,
            hb_g_dl=req.hb_g_dl,
            ifa_tablets_given=req.ifa_tablets_given,
            school_going_flag=req.school_going_flag,
            recorded_by=principal.user_id,
        )
        ben.school_going_flag = req.school_going_flag
        db.add(row)
        severe_anaemia = req.hb_g_dl is not None and req.hb_g_dl < 7.0
        await log_audit_event(
            db,
            actor_id=principal.user_id,
            action="ADOLESCENT_ASSESSMENT_RECORDED",
            target_id=row.assessment_id,
            payload={
                "pseudonym_id": pseudonym_id,
                "bmi": bmi,
                "hb_g_dl": req.hb_g_dl,
                "severe_anaemia_flag": severe_anaemia,
            },
        )
        await db.commit()
        await db.refresh(row)
        return AdolescentAssessmentResponse(
            assessment_id=row.assessment_id,
            pseudonym_id=row.pseudonym_id,
            awc_id=row.awc_id,
            assessed_date=row.assessed_date,
            weight_kg=row.weight_kg,
            height_cm=row.height_cm,
            bmi=row.bmi,
            hb_g_dl=row.hb_g_dl,
            ifa_tablets_given=row.ifa_tablets_given,
            school_going_flag=row.school_going_flag,
            severe_anaemia_flag=severe_anaemia,
            recorded_by=row.recorded_by,
            created_at=row.created_at,
        )

    def _serialize_reg_request(self, row: FamilyRegistrationRequest) -> AwwRegistrationRequestItem:
        return AwwRegistrationRequestItem(
            request_id=row.request_id,
            account_id=row.account_id,
            awc_id=row.awc_id,
            category=row.category,
            beneficiary_name=decrypt_pii(row.beneficiary_name_enc),
            guardian_name=decrypt_pii(row.guardian_name_enc) if row.guardian_name_enc else None,
            phone=decrypt_pii(row.phone_enc),
            phone_last4=row.phone_last4,
            payload_json=dict(row.payload_json or {}),
            status=row.status,
            review_notes=row.review_notes,
            created_pseudonym_id=row.created_pseudonym_id,
            created_at=row.created_at,
            reviewed_at=row.reviewed_at,
        )

    async def list_registration_requests(
        self,
        db: AsyncSession,
        principal: Principal,
        status_filter: str | None = "PENDING",
        awc_id: str | None = None,
    ) -> list[AwwRegistrationRequestItem]:
        await apply_rls_context(db, principal)
        target_awc = _resolve_awc_id(principal, awc_id)
        stmt = select(FamilyRegistrationRequest).where(
            FamilyRegistrationRequest.awc_id == target_awc
        )
        if status_filter:
            stmt = stmt.where(FamilyRegistrationRequest.status == status_filter.upper())
        rows = (
            await db.scalars(stmt.order_by(FamilyRegistrationRequest.created_at.desc()))
        ).all()
        return [self._serialize_reg_request(r) for r in rows]

    async def approve_registration_request(
        self,
        db: AsyncSession,
        principal: Principal,
        request_id: str,
        req: AwwRegistrationDecisionRequest,
    ) -> AwwRegistrationRequestItem:
        await apply_rls_context(db, principal)
        target_awc = _resolve_awc_id(principal)
        row = await db.scalar(
            select(FamilyRegistrationRequest).where(
                FamilyRegistrationRequest.request_id == request_id,
                FamilyRegistrationRequest.awc_id == target_awc,
            )
        )
        if row is None:
            raise HTTPException(status_code=404, detail="Registration request not found")
        if row.status != "PENDING":
            raise HTTPException(status_code=409, detail="Registration request already processed")

        now = get_now()
        payload = dict(row.payload_json or {})
        ben_type = (
            row.category
            if row.category in {"PREGNANT", "LACTATING", "ADOLESCENT"}
            else "CHILD"
        )
        sex = payload.get("sex") or ("F" if ben_type in {"PREGNANT", "LACTATING", "ADOLESCENT"} else "M")
        dob_raw = payload.get("dob")
        dob_val = date.fromisoformat(dob_raw) if dob_raw else (now.date() - timedelta(days=365))
        village = principal.village_lgd_code or "538401"
        sector_id = principal.sector_id or "GDC-SEC-01"
        block_id = principal.block_id or "GDC-BLK-01"
        district_id = principal.district_id or "GDC"
        src_ref = f"FREG-{uuid4().hex[:10].upper()}"
        pid = mint_keyed_pseudonym(block_id, row.awc_id, src_ref)

        db.add(
            Beneficiary(
                pseudonym_id=pid,
                source_child_ref=src_ref,
                awc_id=row.awc_id,
                village_lgd_code=village,
                sector_id=sector_id,
                block_id=block_id,
                district_id=district_id,
                sex=sex,
                dob=dob_val,
                beneficiary_type=ben_type,
                status="ACTIVE",
            )
        )
        await db.flush()

        await set_system_rls_context(db)
        ben_name = decrypt_pii(row.beneficiary_name_enc)
        guard_name = decrypt_pii(row.guardian_name_enc) if row.guardian_name_enc else "Guardian"
        phone_plain = decrypt_pii(row.phone_enc)
        db.add(
            BeneficiaryPii(
                pseudonym_id=pid,
                child_name_enc=encrypt_pii(ben_name).encode("utf-8"),
                mother_name_enc=encrypt_pii(guard_name).encode("utf-8"),
                dob_enc=encrypt_pii(dob_val.isoformat()).encode("utf-8"),
                village_lgd_code=village,
                dob_year=dob_val.year,
            )
        )
        db.add(
            GuardianContact(
                contact_id=f"GC-{uuid4().hex[:12].upper()}",
                pseudonym_id=pid,
                phone_enc=encrypt_pii(phone_plain).encode("utf-8"),
                phone_last4=row.phone_last4,
                preferred_locale="mr",
            )
        )
        await apply_rls_context(db, principal)
        if ben_type in {"PREGNANT", "LACTATING"}:
            edd_raw = payload.get("edd")
            deliv_raw = payload.get("delivery_date")
            db.add(
                MaternalProfile(
                    mother_pseudonym_id=pid,
                    awc_id=row.awc_id,
                    village_lgd_code=village,
                    gestational_week=payload.get("gestational_week"),
                    edd_date=date.fromisoformat(edd_raw) if edd_raw else None,
                    delivery_date=date.fromisoformat(deliv_raw) if deliv_raw else None,
                    status=ben_type,
                )
            )
        if row.account_id or phone_plain:
            from app.beneficiary.linking import ensure_household_account_link

            await ensure_household_account_link(
                db,
                pseudonym_id=pid,
                category=ben_type,
                guardian_phone=phone_plain,
                relation="MOTHER" if ben_type in {"PREGNANT", "LACTATING"} else "FAMILY",
                preferred_locale="mr",
                account_id=row.account_id,
                restore_principal=principal,
            )

        row.status = "APPROVED"
        row.created_pseudonym_id = pid
        row.reviewed_by = principal.user_id
        row.review_notes = req.review_notes
        row.reviewed_at = now
        await log_audit_event(
            db,
            actor_id=principal.user_id,
            action="FAMILY_REGISTRATION_APPROVED",
            target_id=row.request_id,
            payload={"created_pseudonym_id": pid, "awc_id": row.awc_id},
        )
        await db.commit()
        await db.refresh(row)
        return self._serialize_reg_request(row)

    async def reject_registration_request(
        self,
        db: AsyncSession,
        principal: Principal,
        request_id: str,
        req: AwwRegistrationDecisionRequest,
    ) -> AwwRegistrationRequestItem:
        await apply_rls_context(db, principal)
        target_awc = _resolve_awc_id(principal)
        row = await db.scalar(
            select(FamilyRegistrationRequest).where(
                FamilyRegistrationRequest.request_id == request_id,
                FamilyRegistrationRequest.awc_id == target_awc,
            )
        )
        if row is None:
            raise HTTPException(status_code=404, detail="Registration request not found")
        if row.status != "PENDING":
            raise HTTPException(status_code=409, detail="Registration request already processed")

        row.status = "REJECTED"
        row.reviewed_by = principal.user_id
        row.review_notes = req.review_notes
        row.reviewed_at = get_now()
        await log_audit_event(
            db,
            actor_id=principal.user_id,
            action="FAMILY_REGISTRATION_REJECTED",
            target_id=row.request_id,
            payload={"review_notes": req.review_notes},
        )
        await db.commit()
        await db.refresh(row)
        return self._serialize_reg_request(row)
