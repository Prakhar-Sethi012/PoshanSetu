from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.beneficiary.schemas import GrievanceTicketResponse
from app.oversight.schemas import (
    CentreWorkerItem,
    FraudAlertItem,
    FraudAlertResolveRequest,
    OversightGrievanceUpdateRequest,
    SupervisionVisitCreateRequest,
    SupervisionVisitResponse,
    WorkerTaskCreateRequest,
    WorkerTaskResponse,
)
from app.oversight.service import OversightService
from app.shared.auth_stub import (
    DistrictQualityAlertsPrincipal,
    FieldAndCdpoPrincipal,
    FieldStaffPrincipal,
    LinkageOversightPrincipal,
)
from app.shared.db import get_db

router = APIRouter(tags=["oversight"])
_oversight_service = OversightService()


@router.get("/centre-visits", response_model=list[SupervisionVisitResponse])
async def list_centre_visits(
    principal: DistrictQualityAlertsPrincipal,
    awc_id: str | None = Query(default=None),
    month: str | None = Query(default=None, pattern=r"^\d{4}-\d{2}$"),
    db: AsyncSession = Depends(get_db),
) -> list[SupervisionVisitResponse]:
    return await _oversight_service.list_centre_visits(
        db, principal, awc_id=awc_id, month=month
    )


@router.post("/centre-visits", response_model=SupervisionVisitResponse)
async def create_centre_visit(
    payload: SupervisionVisitCreateRequest,
    principal: LinkageOversightPrincipal,
    db: AsyncSession = Depends(get_db),
) -> SupervisionVisitResponse:
    return await _oversight_service.create_centre_visit(db, principal, payload)


@router.get("/centre-workers", response_model=list[CentreWorkerItem])
async def list_centre_workers(
    principal: LinkageOversightPrincipal,
    awc_id: str | None = Query(default=None),
    db: AsyncSession = Depends(get_db),
) -> list[CentreWorkerItem]:
    return await _oversight_service.list_centre_workers(db, principal, awc_id=awc_id)


@router.get("/worker-tasks", response_model=list[WorkerTaskResponse])
async def list_worker_tasks(
    principal: FieldAndCdpoPrincipal,
    awc_id: str | None = Query(default=None),
    done: bool | None = Query(default=None),
    db: AsyncSession = Depends(get_db),
) -> list[WorkerTaskResponse]:
    return await _oversight_service.list_worker_tasks(
        db, principal, awc_id=awc_id, done=done
    )


@router.post("/worker-tasks", response_model=WorkerTaskResponse)
async def create_worker_task(
    payload: WorkerTaskCreateRequest,
    principal: LinkageOversightPrincipal,
    db: AsyncSession = Depends(get_db),
) -> WorkerTaskResponse:
    return await _oversight_service.create_worker_task(db, principal, payload)


@router.post("/worker-tasks/{task_id}/done", response_model=WorkerTaskResponse)
async def mark_worker_task_done(
    task_id: str,
    principal: FieldStaffPrincipal,
    db: AsyncSession = Depends(get_db),
) -> WorkerTaskResponse:
    return await _oversight_service.mark_task_done(db, principal, task_id)


@router.get("/fraud-alerts", response_model=list[FraudAlertItem])
async def list_fraud_alerts(
    principal: LinkageOversightPrincipal,
    status: str | None = Query(default="OPEN"),
    awc_id: str | None = Query(default=None),
    db: AsyncSession = Depends(get_db),
) -> list[FraudAlertItem]:
    return await _oversight_service.list_fraud_alerts(
        db, principal, status=status, awc_id=awc_id
    )


@router.post("/fraud-alerts/{alert_id}/resolve", response_model=FraudAlertItem)
async def resolve_fraud_alert(
    alert_id: str,
    payload: FraudAlertResolveRequest,
    principal: LinkageOversightPrincipal,
    db: AsyncSession = Depends(get_db),
) -> FraudAlertItem:
    return await _oversight_service.resolve_fraud_alert(
        db, principal, alert_id, payload
    )


@router.get("/grievances", response_model=list[GrievanceTicketResponse])
async def list_oversight_grievances(
    principal: LinkageOversightPrincipal,
    status: str | None = Query(default=None),
    awc_id: str | None = Query(default=None),
    open_only: bool = Query(default=False),
    db: AsyncSession = Depends(get_db),
) -> list[GrievanceTicketResponse]:
    return await _oversight_service.list_grievances(
        db, principal, status=status, awc_id=awc_id, open_only=open_only
    )


@router.patch("/grievances/{ticket_id}", response_model=GrievanceTicketResponse)
async def update_oversight_grievance(
    ticket_id: str,
    payload: OversightGrievanceUpdateRequest,
    principal: LinkageOversightPrincipal,
    db: AsyncSession = Depends(get_db),
) -> GrievanceTicketResponse:
    return await _oversight_service.update_grievance(
        db, principal, ticket_id, payload
    )
