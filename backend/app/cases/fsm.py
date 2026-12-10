from fastapi import HTTPException
from app.shared.enums import CaseStatus, ClosureOutcome, Role

TERMINAL_STATUSES: frozenset[CaseStatus] = frozenset(
    {
        CaseStatus.CLOSED_RECOVERED,
        CaseStatus.CLOSED_WITH_PROOF,
        CaseStatus.CLOSED_FALSE_POSITIVE,
        CaseStatus.CLOSED_MIGRATED_OUT,
        CaseStatus.CLOSED_DIED,
    }
)

ALLOWED_TRANSITIONS: dict[CaseStatus, frozenset[CaseStatus]] = {
    CaseStatus.FLAGGED: frozenset(
        {
            CaseStatus.PENDING_REMEASURE,
            CaseStatus.CONFIRMED_CASE,
            CaseStatus.REFERRED,
            CaseStatus.IN_FOLLOWUP,
            CaseStatus.IN_NRC_CARE,
            CaseStatus.CLOSED_FALSE_POSITIVE,
            CaseStatus.CLOSED_MIGRATED_OUT,
            CaseStatus.CLOSED_DIED,
        }
    ),
    CaseStatus.PENDING_REMEASURE: frozenset(
        {
            CaseStatus.FLAGGED,
            CaseStatus.CONFIRMED_CASE,
            CaseStatus.REFERRED,
            CaseStatus.CLOSED_FALSE_POSITIVE,
            CaseStatus.CLOSED_MIGRATED_OUT,
            CaseStatus.CLOSED_DIED,
        }
    ),
    CaseStatus.CONFIRMED_CASE: frozenset(
        {
            CaseStatus.REFERRED,
            CaseStatus.IN_FOLLOWUP,
            CaseStatus.IN_NRC_CARE,
            CaseStatus.CLOSED_WITH_PROOF,
            CaseStatus.CLOSED_MIGRATED_OUT,
            CaseStatus.CLOSED_DIED,
        }
    ),
    CaseStatus.REFERRED: frozenset(
        {
            CaseStatus.ARRIVED_VERIFIED,
            CaseStatus.IN_NRC_CARE,
            CaseStatus.IN_FOLLOWUP,
            CaseStatus.CLOSED_WITH_PROOF,
            CaseStatus.CLOSED_MIGRATED_OUT,
            CaseStatus.CLOSED_DIED,
        }
    ),
    CaseStatus.ARRIVED_VERIFIED: frozenset(
        {
            CaseStatus.IN_NRC_CARE,
            CaseStatus.IN_FOLLOWUP,
            CaseStatus.POST_DISCHARGE_FOLLOWUP,
            CaseStatus.CLOSED_RECOVERED,
            CaseStatus.CLOSED_WITH_PROOF,
            CaseStatus.CLOSED_MIGRATED_OUT,
            CaseStatus.CLOSED_DIED,
        }
    ),
    CaseStatus.IN_NRC_CARE: frozenset(
        {
            CaseStatus.POST_DISCHARGE_FOLLOWUP,
            CaseStatus.CLOSED_MIGRATED_OUT,
            CaseStatus.CLOSED_DIED,
        }
    ),
    CaseStatus.IN_FOLLOWUP: frozenset(
        {
            CaseStatus.REFERRED,
            CaseStatus.IN_NRC_CARE,
            CaseStatus.CLOSED_RECOVERED,
            CaseStatus.CLOSED_WITH_PROOF,
            CaseStatus.CLOSED_FALSE_POSITIVE,
            CaseStatus.CLOSED_MIGRATED_OUT,
            CaseStatus.CLOSED_DIED,
        }
    ),
    CaseStatus.POST_DISCHARGE_FOLLOWUP: frozenset(
        {
            CaseStatus.REFERRED,
            CaseStatus.IN_NRC_CARE,
            CaseStatus.CLOSED_RECOVERED,
            CaseStatus.CLOSED_WITH_PROOF,
            CaseStatus.CLOSED_FALSE_POSITIVE,
            CaseStatus.CLOSED_MIGRATED_OUT,
            CaseStatus.CLOSED_DIED,
        }
    ),
    CaseStatus.CLOSED_RECOVERED: frozenset(),
    CaseStatus.CLOSED_WITH_PROOF: frozenset(),
    CaseStatus.CLOSED_FALSE_POSITIVE: frozenset(),
    CaseStatus.CLOSED_MIGRATED_OUT: frozenset(),
    CaseStatus.CLOSED_DIED: frozenset(),
}

CLOSURE_OUTCOME_TO_STATUS: dict[ClosureOutcome, CaseStatus] = {
    ClosureOutcome.RECOVERED_AT_AWC: CaseStatus.CLOSED_RECOVERED,
    ClosureOutcome.NRC_DISCHARGED_RECOVERED: CaseStatus.CLOSED_RECOVERED,
    ClosureOutcome.PHC_OUTPATIENT_TREATED: CaseStatus.CLOSED_WITH_PROOF,
    ClosureOutcome.FAMILY_REFUSED_COUNSELLED: CaseStatus.CLOSED_WITH_PROOF,
    ClosureOutcome.FALSE_POSITIVE_REMEASURED: CaseStatus.CLOSED_FALSE_POSITIVE,
    ClosureOutcome.MIGRATED_OUT: CaseStatus.CLOSED_MIGRATED_OUT,
    ClosureOutcome.DIED: CaseStatus.CLOSED_DIED,
}


def validate_transition(from_status: CaseStatus, to_status: CaseStatus) -> None:
    allowed = ALLOWED_TRANSITIONS.get(from_status, frozenset())
    if to_status not in allowed:
        raise HTTPException(
            status_code=409,
            detail=f"Illegal case transition: {from_status.value} -> {to_status.value}",
        )


def validate_ownership_invariants(
    owner_user_id: str | None,
    owner_role: str | Role | None,
    sla_due_at: object | None,
    escalation_level: int | None,
) -> None:
    if not owner_user_id or not owner_role or sla_due_at is None or escalation_level is None:
        raise HTTPException(
            status_code=422,
            detail="Case mutation requires non-null owner_user_id, owner_role, sla_due_at, and escalation_level",
        )
