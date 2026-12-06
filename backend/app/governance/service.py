from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.cdpo.models import AwcDirectory
from app.governance.models import SecurityIncident
from app.identity.models import Beneficiary
from app.shared.auth_stub import Principal


async def is_district_export_frozen(db: AsyncSession, district_id: str) -> bool:
    incident_id = await db.scalar(
        select(SecurityIncident.incident_id)
        .where(
            SecurityIncident.district_id == district_id,
            SecurityIncident.status != "RESOLVED",
            SecurityIncident.exports_frozen.is_(True),
        )
        .limit(1)
    )
    return incident_id is not None


async def assert_exports_not_frozen(
    db: AsyncSession, principal: Principal
) -> None:
    district_ids: list[str] = []
    if principal.district_id:
        district_ids = [principal.district_id]
    elif principal.block_id:
        district_ids = list(
            (
                await db.scalars(
                    select(AwcDirectory.district_id)
                    .where(AwcDirectory.block_id == principal.block_id)
                    .distinct()
                )
            ).all()
        )
        if not district_ids:
            district_ids = list(
                (
                    await db.scalars(
                        select(Beneficiary.district_id)
                        .where(
                            Beneficiary.block_id == principal.block_id,
                            Beneficiary.district_id.is_not(None),
                        )
                        .distinct()
                    )
                ).all()
            )
    elif principal.sector_id:
        district_ids = list(
            (
                await db.scalars(
                    select(AwcDirectory.district_id)
                    .where(AwcDirectory.sector_id == principal.sector_id)
                    .distinct()
                )
            ).all()
        )
    if not district_ids:
        raise HTTPException(status_code=403, detail="District export scope is required")
    for district_id in district_ids:
        if await is_district_export_frozen(db, district_id):
            raise HTTPException(status_code=423, detail="EXPORTS_FROZEN")
