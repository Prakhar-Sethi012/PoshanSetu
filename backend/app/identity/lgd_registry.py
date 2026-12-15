from __future__ import annotations

import csv
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.cdpo.models import AwcDirectory
from app.shared.identity_stub import BeneficiaryMintDTO

_LGD_CSV_PATH = (
    Path(__file__).resolve().parents[2]
    / "data"
    / "reference"
    / "gadchiroli_lgd_hierarchy.csv"
)


@dataclass(frozen=True)
class LgdAwcEntry:
    district_id: str
    district_name: str
    block_id: str
    block_name: str
    sector_id: str
    sector_name: str
    village_lgd_code: str
    village_name: str
    phc_id: str
    phc_name: str
    awc_id: str


@lru_cache(maxsize=1)
def get_lgd_hierarchy_map() -> dict[str, LgdAwcEntry]:
    """Load canonical Gadchiroli LGD hierarchy indexed by awc_id."""
    if not _LGD_CSV_PATH.exists():
        raise FileNotFoundError(f"Canonical LGD reference CSV not found: {_LGD_CSV_PATH}")

    entries: dict[str, LgdAwcEntry] = {}
    with _LGD_CSV_PATH.open("r", encoding="utf-8", newline="") as fh:
        for row in csv.DictReader(fh):
            awc_id = row["awc_id"].strip()
            entries[awc_id] = LgdAwcEntry(
                district_id=row["district_id"].strip(),
                district_name=row["district_name"].strip(),
                block_id=row["block_id"].strip(),
                block_name=row["block_name"].strip(),
                sector_id=row["sector_id"].strip(),
                sector_name=row["sector_name"].strip(),
                village_lgd_code=row["village_lgd_code"].strip(),
                village_name=row["village_name"].strip(),
                phc_id=row["phc_id"].strip(),
                phc_name=row["phc_name"].strip(),
                awc_id=awc_id,
            )
    return entries


def get_awc_hierarchy(awc_id: str) -> LgdAwcEntry | None:
    return get_lgd_hierarchy_map().get(awc_id.strip())


def _validate_dto_against_entry(
    dto: BeneficiaryMintDTO, canonical: LgdAwcEntry
) -> LgdAwcEntry:
    awc_id = dto.awc_id.strip()
    mismatches: list[str] = []
    if dto.district_id.strip() != canonical.district_id:
        mismatches.append(f"district_id={dto.district_id} (expected {canonical.district_id})")
    if dto.block_id.strip() != canonical.block_id:
        mismatches.append(f"block_id={dto.block_id} (expected {canonical.block_id})")
    if dto.sector_id.strip() != canonical.sector_id:
        mismatches.append(f"sector_id={dto.sector_id} (expected {canonical.sector_id})")
    if dto.village_lgd_code.strip() != canonical.village_lgd_code:
        mismatches.append(
            f"village_lgd_code={dto.village_lgd_code} (expected {canonical.village_lgd_code})"
        )

    if mismatches:
        raise HTTPException(
            status_code=400,
            detail=f"LGD hierarchy mismatch for {awc_id}: " + ", ".join(mismatches),
        )
    return canonical


async def resolve_awc_hierarchy(
    db: AsyncSession | None, awc_id: str
) -> LgdAwcEntry | None:
    """Resolve AWC hierarchy from canonical CSV first, then active awc_directory rows."""
    cleaned_id = awc_id.strip()
    canonical = get_awc_hierarchy(cleaned_id)
    if canonical is not None:
        return canonical
    if db is None:
        return None
    row = await db.scalar(
        select(AwcDirectory).where(
            AwcDirectory.awc_id == cleaned_id,
            AwcDirectory.is_active.is_(True),
        )
    )
    if row is None:
        return None
    return LgdAwcEntry(
        district_id=row.district_id.strip(),
        district_name=row.district_id.strip(),
        block_id=row.block_id.strip(),
        block_name=row.block_id.strip(),
        sector_id=row.sector_id.strip(),
        sector_name=row.sector_id.strip(),
        village_lgd_code=row.village_lgd_code.strip(),
        village_name=row.awc_name.strip(),
        phc_id=(row.phc_id or "").strip(),
        phc_name=(row.phc_id or "").strip(),
        awc_id=row.awc_id.strip(),
    )


def validate_mint_lgd_hierarchy(dto: BeneficiaryMintDTO) -> LgdAwcEntry:
    """Validate that dto.awc_id and its parent LGD codes match gadchiroli_lgd_hierarchy.csv."""
    awc_id = dto.awc_id.strip()
    canonical = get_awc_hierarchy(awc_id)
    if canonical is None:
        raise HTTPException(
            status_code=400,
            detail=f"Unknown awc_id '{awc_id}': not found in canonical LGD registry",
        )
    return _validate_dto_against_entry(dto, canonical)


async def validate_mint_lgd_hierarchy_db(
    db: AsyncSession | None, dto: BeneficiaryMintDTO
) -> LgdAwcEntry:
    """Validate dto.awc_id and hierarchy against canonical CSV or active awc_directory."""
    awc_id = dto.awc_id.strip()
    canonical = await resolve_awc_hierarchy(db, awc_id)
    if canonical is None:
        raise HTTPException(
            status_code=400,
            detail=f"Unknown awc_id '{awc_id}': not found in canonical LGD registry",
        )
    return _validate_dto_against_entry(dto, canonical)
