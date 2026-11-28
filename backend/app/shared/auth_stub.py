from fastapi import Header, HTTPException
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


async def set_system_rls_context(db: AsyncSession) -> None:
    """Temporarily set SYSTEM RLS context for trusted internal vault operations."""
    await db.execute(
        text(
            "SELECT set_config('app.role', 'SYSTEM', true), "
            "set_config('app.scope_id', '', true)"
        )
    )


def require_role(*allowed_roles: Role):
    """Frozen FastAPI dependency signature enforcing JWT auth (with optional stub fallback) + RBAC."""

    async def _dep(
        authorization: str | None = Header(default=None),
        x_dev_role: str | None = Header(default=None),
        x_dev_scope_id: str | None = Header(default="GDC-BLK-01"),
    ) -> Principal:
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
            principal = Principal(
                user_id=str(claims["sub"]),
                role=role,
                awc_id=claims.get("awc_id"),
                village_lgd_code=claims.get("village_lgd_code"),
                sector_id=claims.get("sector_id"),
                block_id=claims.get("block_id"),
                phc_id=claims.get("phc_id"),
                district_id=claims.get("district_id"),
            )
        elif (settings := get_settings()).auth_stub_mode and settings.env in {
            "development",
            "demo",
        }:
            try:
                role = Role(x_dev_role) if x_dev_role else Role.AWW
            except ValueError as exc:
                raise HTTPException(status_code=401, detail="Invalid X-Dev-Role header") from exc
            principal = Principal(
                user_id=f"stub-{role.lower()}-01",
                role=role,
                awc_id=x_dev_scope_id if role == Role.AWW else None,
                village_lgd_code=x_dev_scope_id if role == Role.ASHA else None,
                sector_id=x_dev_scope_id if role == Role.SUPERVISOR else None,
                block_id=x_dev_scope_id if role == Role.CDPO else None,
                phc_id=x_dev_scope_id if role == Role.PHC_MO else None,
                district_id=x_dev_scope_id if role == Role.DPO else None,
            )
        else:
            raise HTTPException(status_code=401, detail="Bearer token required")

        if allowed_roles and principal.role not in allowed_roles:
            raise HTTPException(status_code=403, detail=f"Role {principal.role} not permitted")
        return principal

    return _dep
