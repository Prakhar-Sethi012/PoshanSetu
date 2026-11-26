import os
from fastapi import Header, HTTPException
from pydantic import BaseModel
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


def require_role(*allowed_roles: Role):
    """Frozen FastAPI dependency signature. Dev A swaps internals to real JWT + Postgres RLS."""
    async def _dep(
        x_dev_role: str | None = Header(default=None),
        x_dev_scope_id: str | None = Header(default="GDC-BLK-01"),
    ) -> Principal:
        if os.getenv("AUTH_STUB_MODE", "true").lower() != "true":
            raise HTTPException(status_code=501, detail="Wire real JWT/RLS handler in app/auth/")
        try:
            role = Role(x_dev_role) if x_dev_role else Role.AWW
        except ValueError:
            raise HTTPException(status_code=401, detail="Invalid X-Dev-Role header")
        if allowed_roles and role not in allowed_roles:
            raise HTTPException(status_code=403, detail=f"Role {role} not permitted")
        return Principal(
            user_id=f"stub-{role.lower()}-01",
            role=role,
            awc_id=x_dev_scope_id if role == Role.AWW else None,
            village_lgd_code=x_dev_scope_id if role == Role.ASHA else None,
            sector_id=x_dev_scope_id if role == Role.SUPERVISOR else None,
            block_id=x_dev_scope_id if role == Role.CDPO else None,
            phc_id=x_dev_scope_id if role == Role.PHC_MO else None,
            district_id=x_dev_scope_id if role == Role.DPO else None,
        )

    return _dep
