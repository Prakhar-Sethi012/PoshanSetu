from typing import Annotated

from fastapi import Depends, Header, HTTPException
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.config import get_settings
from app.shared.enums import Role


class Principal(BaseModel):
    user_id: str
    role: Role
    awc_id: str | None = None
    village_lgd_code: str | None = None
    sector_id: str | None = None
    block_id: str | None = None
    phc_id: str | None = None
    district_id: str | None = None


def get_scope_id(principal: Principal) -> str:
    """Resolve the role-specific scope identifier used for PostgreSQL RLS."""
    mapping = {
        Role.AWW: principal.awc_id,
        Role.ASHA: principal.village_lgd_code,
        Role.SUPERVISOR: principal.sector_id,
        Role.CDPO: principal.block_id,
        Role.PHC_MO: principal.phc_id,
        Role.DPO: principal.district_id,
        Role.BENEFICIARY: principal.user_id,
    }
    return mapping.get(principal.role) or ""


async def apply_rls_context(db: AsyncSession, principal: Principal) -> None:
    """Bind transaction-local PostgreSQL RLS GUCs (app.role, app.scope_id)."""
    await db.execute(
        text(
            "SELECT set_config('app.role', :role, true), "
            "set_config('app.scope_id', :scope_id, true)"
        ),
        {
            "role": principal.role.value,
            "scope_id": get_scope_id(principal),
        },
    )


apply_principal_rls_context = apply_rls_context


async def set_system_rls_context(db: AsyncSession) -> None:
    """Temporarily set SYSTEM RLS context for trusted internal vault operations."""
    await db.execute(
        text(
            "SELECT set_config('app.role', 'SYSTEM', true), "
            "set_config('app.scope_id', '', true)"
        )
    )


_DEFAULT_STUB_SCOPES: dict[Role, str] = {
    Role.AWW: "AWC-GDC-001",
    Role.ASHA: "538401",
    Role.SUPERVISOR: "GDC-SEC-01",
    Role.CDPO: "GDC-BLK-01",
    Role.PHC_MO: "PHC-GDC-01",
    Role.DPO: "GDC",
    Role.BENEFICIARY: "ACC-STUB-01",
}


def resolve_principal_from_headers(
    authorization: str | None = None,
    x_dev_role: str | None = None,
    x_dev_scope_id: str | None = None,
) -> Principal:
    """Resolve authenticated Principal from Bearer JWT or non-production stub headers."""
    if authorization is not None:
        scheme, _, token = authorization.partition(" ")
        if scheme.lower() != "bearer" or not token.strip():
            raise HTTPException(status_code=401, detail="Invalid Authorization header")
        from app.auth.security import decode_access_token

        claims = decode_access_token(token.strip())
        try:
            role = Role(claims["role"])
        except (KeyError, ValueError) as exc:
            raise HTTPException(status_code=401, detail="Invalid role claim in token") from exc
        return Principal(
            user_id=str(claims["sub"]),
            role=role,
            awc_id=claims.get("awc_id"),
            village_lgd_code=claims.get("village_lgd_code"),
            sector_id=claims.get("sector_id"),
            block_id=claims.get("block_id"),
            phc_id=claims.get("phc_id"),
            district_id=claims.get("district_id"),
        )
    if (settings := get_settings()).auth_stub_mode and settings.env in {
        "development",
        "demo",
    }:
        try:
            role = Role(x_dev_role) if x_dev_role else Role.AWW
        except ValueError as exc:
            raise HTTPException(status_code=401, detail="Invalid X-Dev-Role header") from exc
        effective_scope = x_dev_scope_id or _DEFAULT_STUB_SCOPES[role]
        return Principal(
            user_id=effective_scope if role == Role.BENEFICIARY else f"stub-{role.lower()}-01",
            role=role,
            awc_id=effective_scope if role == Role.AWW else None,
            village_lgd_code=effective_scope if role == Role.ASHA else None,
            sector_id=effective_scope if role == Role.SUPERVISOR else None,
            block_id=effective_scope if role == Role.CDPO else None,
            phc_id=effective_scope if role == Role.PHC_MO else None,
            district_id=effective_scope if role == Role.DPO else None,
        )
    raise HTTPException(status_code=401, detail="Bearer token required")


def require_role(*allowed_roles: Role):
    """Frozen FastAPI dependency signature enforcing JWT auth (with optional stub fallback) + RBAC."""

    async def _dep(
        authorization: str | None = Header(default=None),
        x_dev_role: str | None = Header(default=None),
        x_dev_scope_id: str | None = Header(default=None),
    ) -> Principal:
        principal = resolve_principal_from_headers(authorization, x_dev_role, x_dev_scope_id)

        if allowed_roles and principal.role not in allowed_roles:
            raise HTTPException(status_code=403, detail=f"Role {principal.role} not permitted")
        return principal

    return _dep


def require_policy(policy_key: str):
    """Resolve a named RBAC policy from ROUTE_ROLE_POLICY into a FastAPI dependency."""
    return require_role(*ROUTE_ROLE_POLICY[policy_key])


ROUTE_ROLE_POLICY: dict[str, tuple[Role, ...]] = {
    "any_authenticated": (),
    "field_staff": (Role.AWW, Role.ASHA, Role.SUPERVISOR),
    "field_and_cdpo": (Role.AWW, Role.ASHA, Role.SUPERVISOR, Role.CDPO),
    "field_and_phc_mo": (Role.AWW, Role.ASHA, Role.SUPERVISOR, Role.PHC_MO),
    "clinical_care": (Role.AWW, Role.ASHA, Role.SUPERVISOR, Role.CDPO, Role.PHC_MO),
    "all_domain_roles": (
        Role.AWW,
        Role.ASHA,
        Role.SUPERVISOR,
        Role.CDPO,
        Role.PHC_MO,
        Role.DPO,
    ),
    "ml_scoring": (Role.AWW, Role.SUPERVISOR, Role.PHC_MO, Role.CDPO),
    "clinical_leadership": (Role.SUPERVISOR, Role.PHC_MO, Role.CDPO, Role.DPO),
    "ingest_write": (Role.AWW, Role.SUPERVISOR, Role.CDPO),
    "ingest_read": (Role.AWW, Role.SUPERVISOR, Role.CDPO, Role.DPO),
    "phc_oversight": (Role.PHC_MO, Role.SUPERVISOR, Role.CDPO),
    "phc_verification": (Role.PHC_MO, Role.SUPERVISOR),
    "asha_only": (Role.ASHA,),
    "asha_oversight": (Role.ASHA, Role.SUPERVISOR),
    "aww_only": (Role.AWW,),
    "aww_oversight": (Role.AWW, Role.SUPERVISOR),
    "home_visit_read": (Role.AWW, Role.ASHA, Role.SUPERVISOR),
    "home_visit_write": (Role.AWW, Role.ASHA),
    "stock_ops": (Role.AWW, Role.SUPERVISOR, Role.CDPO),
    "linkage_oversight": (Role.SUPERVISOR, Role.CDPO),
    "district_quality_alerts": (Role.SUPERVISOR, Role.CDPO, Role.DPO),
    "quality_dashboard": (Role.AWW, Role.SUPERVISOR, Role.CDPO, Role.DPO),
    "cdpo_only": (Role.CDPO,),
    "district_executive": (Role.CDPO, Role.DPO),
    "beneficiary_only": (Role.BENEFICIARY,),
    "escort_barrier_review": (Role.ASHA, Role.SUPERVISOR, Role.CDPO),
    "consent_access": (
        Role.AWW,
        Role.ASHA,
        Role.SUPERVISOR,
        Role.CDPO,
        Role.PHC_MO,
        Role.BENEFICIARY,
    ),
}

AnyAuthenticatedPrincipal = Annotated[
    Principal, Depends(require_role(*ROUTE_ROLE_POLICY["any_authenticated"]))
]
AllDomainRolesPrincipal = Annotated[
    Principal, Depends(require_role(*ROUTE_ROLE_POLICY["all_domain_roles"]))
]
FieldStaffPrincipal = Annotated[
    Principal, Depends(require_role(*ROUTE_ROLE_POLICY["field_staff"]))
]
FieldAndCdpoPrincipal = Annotated[
    Principal, Depends(require_role(*ROUTE_ROLE_POLICY["field_and_cdpo"]))
]
FieldAndPhcMoPrincipal = Annotated[
    Principal, Depends(require_role(*ROUTE_ROLE_POLICY["field_and_phc_mo"]))
]
ClinicalCarePrincipal = Annotated[
    Principal, Depends(require_role(*ROUTE_ROLE_POLICY["clinical_care"]))
]
EscortBarrierPrincipal = Annotated[
    Principal, Depends(require_role(*ROUTE_ROLE_POLICY["escort_barrier_review"]))
]
IngestWritePrincipal = Annotated[
    Principal, Depends(require_role(*ROUTE_ROLE_POLICY["ingest_write"]))
]
IngestReadPrincipal = Annotated[
    Principal, Depends(require_role(*ROUTE_ROLE_POLICY["ingest_read"]))
]
PhcOversightPrincipal = Annotated[
    Principal, Depends(require_role(*ROUTE_ROLE_POLICY["phc_oversight"]))
]
PhcVerificationPrincipal = Annotated[
    Principal, Depends(require_role(*ROUTE_ROLE_POLICY["phc_verification"]))
]
AshaPrincipal = Annotated[
    Principal, Depends(require_role(*ROUTE_ROLE_POLICY["asha_only"]))
]
AshaOversightPrincipal = Annotated[
    Principal, Depends(require_role(*ROUTE_ROLE_POLICY["asha_oversight"]))
]
AwwPrincipal = Annotated[
    Principal, Depends(require_role(*ROUTE_ROLE_POLICY["aww_only"]))
]
AwwOversightPrincipal = Annotated[
    Principal, Depends(require_role(*ROUTE_ROLE_POLICY["aww_oversight"]))
]
StockOpsPrincipal = Annotated[
    Principal, Depends(require_role(*ROUTE_ROLE_POLICY["stock_ops"]))
]
LinkageOversightPrincipal = Annotated[
    Principal, Depends(require_role(*ROUTE_ROLE_POLICY["linkage_oversight"]))
]
DistrictQualityAlertsPrincipal = Annotated[
    Principal, Depends(require_role(*ROUTE_ROLE_POLICY["district_quality_alerts"]))
]
QualityDashboardPrincipal = Annotated[
    Principal, Depends(require_role(*ROUTE_ROLE_POLICY["quality_dashboard"]))
]
CdpoPrincipal = Annotated[
    Principal, Depends(require_role(*ROUTE_ROLE_POLICY["cdpo_only"]))
]
DistrictExecutivePrincipal = Annotated[
    Principal, Depends(require_role(*ROUTE_ROLE_POLICY["district_executive"]))
]
BeneficiaryPrincipal = Annotated[
    Principal, Depends(require_role(*ROUTE_ROLE_POLICY["beneficiary_only"]))
]
ConsentAccessPrincipal = Annotated[
    Principal, Depends(require_role(*ROUTE_ROLE_POLICY["consent_access"]))
]

RequireAnyAuthenticated = Depends(require_role(*ROUTE_ROLE_POLICY["any_authenticated"]))
RequireClinicalCare = Depends(require_role(*ROUTE_ROLE_POLICY["clinical_care"]))
RequireAllDomainRoles = Depends(require_role(*ROUTE_ROLE_POLICY["all_domain_roles"]))
RequireMlScoring = Depends(require_role(*ROUTE_ROLE_POLICY["ml_scoring"]))
RequireClinicalLeadership = Depends(require_role(*ROUTE_ROLE_POLICY["clinical_leadership"]))
RequireFieldAndPhcMo = Depends(require_role(*ROUTE_ROLE_POLICY["field_and_phc_mo"]))
