from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.aww.schemas import (
    AdolescentAssessmentCreateRequest,
    AdolescentAssessmentResponse,
    AdolescentRegisterRequest,
    AwwRegistrationDecisionRequest,
    AwwRegistrationRequestItem,
    CentreStatusRequest,
    CentreStatusResponse,
    DailyTrackBatchRequest,
    DailyTrackResponse,
    HomeVisitCreateRequest,
    HomeVisitResponse,
    WomanAdolescentRecord,
    WomanRegisterRequest,
)
from app.aww.service import AwwService
from app.shared.auth_stub import AwwOversightPrincipal, AwwPrincipal, Principal, Role, require_role
from app.shared.db import get_db

router = APIRouter(tags=["aww"])
_aww_service = AwwService()

# ASHA workers also make home visits, so they may record and list them.
HomeVisitWriter = Annotated[Principal, Depends(require_role(Role.AWW, Role.ASHA))]
HomeVisitReader = Annotated[Principal, Depends(require_role(Role.AWW, Role.ASHA, Role.SUPERVISOR))]


@router.get("/centre-status", response_model=CentreStatusResponse | None)
async def get_centre_status(
    principal: AwwOversightPrincipal,
    date_param: date | None = Query(default=None, alias="date"),
    awc_id: str | None = Query(default=None),
    db: AsyncSession = Depends(get_db),
) -> CentreStatusResponse | None:
    return await _aww_service.get_centre_status(
        db, principal, session_date=date_param, awc_id=awc_id
    )


@router.post("/centre-status", response_model=CentreStatusResponse)
async def record_centre_status(
    payload: CentreStatusRequest,
    principal: AwwPrincipal,
    db: AsyncSession = Depends(get_db),
) -> CentreStatusResponse:
    return await _aww_service.record_centre_status(db, principal, payload)


@router.get("/daily-track", response_model=DailyTrackResponse)
async def get_daily_track(
    principal: AwwOversightPrincipal,
    date_param: date | None = Query(default=None, alias="date"),
    awc_id: str | None = Query(default=None),
    db: AsyncSession = Depends(get_db),
) -> DailyTrackResponse:
    return await _aww_service.get_daily_track(
        db, principal, track_date=date_param, awc_id=awc_id
    )


@router.post("/daily-track", response_model=DailyTrackResponse)
async def upsert_daily_track(
    payload: DailyTrackBatchRequest,
    principal: AwwPrincipal,
    db: AsyncSession = Depends(get_db),
) -> DailyTrackResponse:
    return await _aww_service.upsert_daily_track(db, principal, payload)


@router.get("/home-visits", response_model=list[HomeVisitResponse])
async def list_home_visits(
    principal: HomeVisitReader,
    pseudonym_id: str | None = Query(default=None),
    case_id: str | None = Query(default=None),
    awc_id: str | None = Query(default=None),
    db: AsyncSession = Depends(get_db),
) -> list[HomeVisitResponse]:
    return await _aww_service.list_home_visits(
        db, principal, pseudonym_id=pseudonym_id, case_id=case_id, awc_id=awc_id
    )


@router.post("/home-visits", response_model=HomeVisitResponse)
async def create_home_visit(
    payload: HomeVisitCreateRequest,
    principal: HomeVisitWriter,
    db: AsyncSession = Depends(get_db),
) -> HomeVisitResponse:
    return await _aww_service.create_home_visit(db, principal, payload)


@router.get("/women", response_model=list[WomanAdolescentRecord])
async def list_women_and_adolescents(
    principal: AwwOversightPrincipal,
    category: str | None = Query(default=None),
    awc_id: str | None = Query(default=None),
    db: AsyncSession = Depends(get_db),
) -> list[WomanAdolescentRecord]:
    return await _aww_service.list_women_and_adolescents(
        db, principal, category=category, awc_id=awc_id
    )


@router.post("/women", response_model=WomanAdolescentRecord)
async def register_woman(
    payload: WomanRegisterRequest,
    principal: AwwPrincipal,
    db: AsyncSession = Depends(get_db),
) -> WomanAdolescentRecord:
    return await _aww_service.register_woman(db, principal, payload)


@router.post("/adolescents", response_model=WomanAdolescentRecord)
async def register_adolescent(
    payload: AdolescentRegisterRequest,
    principal: AwwPrincipal,
    db: AsyncSession = Depends(get_db),
) -> WomanAdolescentRecord:
    return await _aww_service.register_adolescent(db, principal, payload)


@router.post(
    "/adolescents/{pseudonym_id}/assessments",
    response_model=AdolescentAssessmentResponse,
)
async def record_adolescent_assessment(
    pseudonym_id: str,
    payload: AdolescentAssessmentCreateRequest,
    principal: AwwPrincipal,
    db: AsyncSession = Depends(get_db),
) -> AdolescentAssessmentResponse:
    return await _aww_service.record_adolescent_assessment(
        db, principal, pseudonym_id, payload
    )


@router.get("/registration-requests", response_model=list[AwwRegistrationRequestItem])
async def list_registration_requests(
    principal: AwwOversightPrincipal,
    status: str | None = Query(default="PENDING"),
    awc_id: str | None = Query(default=None),
    db: AsyncSession = Depends(get_db),
) -> list[AwwRegistrationRequestItem]:
    return await _aww_service.list_registration_requests(
        db, principal, status_filter=status, awc_id=awc_id
    )


@router.post(
    "/registration-requests/{request_id}/approve",
    response_model=AwwRegistrationRequestItem,
)
async def approve_registration_request(
    request_id: str,
    payload: AwwRegistrationDecisionRequest,
    principal: AwwOversightPrincipal,
    db: AsyncSession = Depends(get_db),
) -> AwwRegistrationRequestItem:
    return await _aww_service.approve_registration_request(
        db, principal, request_id, payload
    )


@router.post(
    "/registration-requests/{request_id}/reject",
    response_model=AwwRegistrationRequestItem,
)
async def reject_registration_request(
    request_id: str,
    payload: AwwRegistrationDecisionRequest,
    principal: AwwOversightPrincipal,
    db: AsyncSession = Depends(get_db),
) -> AwwRegistrationRequestItem:
    return await _aww_service.reject_registration_request(
        db, principal, request_id, payload
    )
