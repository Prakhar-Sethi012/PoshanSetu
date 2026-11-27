from __future__ import annotations

from datetime import date, datetime
import hashlib
import json
from typing import Any

from app.ingestion.schemas import IngestionReceiptDTO


def _normalize_value(val: Any) -> Any:
    if val is None:
        return None
    if isinstance(val, (date, datetime)):
        return val.isoformat()
    if isinstance(val, float):
        return round(val, 4)
    if isinstance(val, str):
        stripped = val.strip()
        return stripped if stripped != "" else None
    return val


def compute_row_sha256(source_type: str, canonical_fields: dict[str, Any]) -> str:
    """Compute canonical deterministic 64-char hex SHA-256 fingerprint for idempotent ingestion."""
    payload = {
        "source_type": source_type.strip().upper(),
        "fields": {k: _normalize_value(v) for k, v in canonical_fields.items()},
    }
    encoded = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


class InMemoryFingerprintRegistry:
    """In-memory SHA-256 fingerprint & batch receipt store for zero-DB execution and testing."""

    def __init__(self) -> None:
        self.seen: dict[str, str | None] = {}
        self.batches: list[IngestionReceiptDTO] = []

    def contains(self, row_sha256: str) -> bool:
        return row_sha256 in self.seen

    def register(self, row_sha256: str, measurement_id: str | None = None) -> None:
        self.seen[row_sha256] = measurement_id

    def record_batch(self, receipt: IngestionReceiptDTO) -> None:
        self.batches.append(receipt)

    def clear(self) -> None:
        self.seen.clear()
        self.batches.clear()


DEFAULT_FINGERPRINT_REGISTRY = InMemoryFingerprintRegistry()
