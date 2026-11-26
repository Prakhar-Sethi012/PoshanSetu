import asyncio
import csv
from datetime import date
from pathlib import Path
from app.shared.identity_stub import BeneficiaryMintDTO, StubIdentityMinter

REFERENCE_DIR = Path(__file__).resolve().parents[1] / "data" / "reference"
LGD_CSV_PATH = REFERENCE_DIR / "gadchiroli_lgd_hierarchy.csv"


async def seed_gadchiroli() -> None:
    """Stub seeder demonstrating Gadchiroli LGD ingestion via StubIdentityMinter."""
    if not LGD_CSV_PATH.exists():
        raise FileNotFoundError(f"Missing reference file: {LGD_CSV_PATH}")

    with LGD_CSV_PATH.open("r", encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))

    minter = StubIdentityMinter()
    minted = []
    for idx, row in enumerate(rows[:5], start=1):
        dto = BeneficiaryMintDTO(
            source_child_ref=f"PT-GDC-SEED-{idx:04d}",
            awc_id=row["awc_id"],
            village_lgd_code=row["village_lgd_code"],
            sector_id=row["sector_id"],
            block_id=row["block_id"],
            district_id=row["district_id"],
            sex="F" if idx % 2 == 0 else "M",
            dob=date(2024, 6, idx),
            child_name=f"Seed Child {idx}",
            mother_name=f"Seed Mother {idx}",
            guardian_phone=f"98000000{idx:02d}",
        )
        result = await minter.mint_beneficiary(None, dto)
        minted.append((row["awc_id"], result.pseudonym_id))

    print(f"Loaded {len(rows)} AWCs from {LGD_CSV_PATH.name}; stub-minted {len(minted)} sample records: {minted}")


if __name__ == "__main__":
    asyncio.run(seed_gadchiroli())
