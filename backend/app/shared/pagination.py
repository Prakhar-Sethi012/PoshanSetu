from __future__ import annotations

import base64
import json
from typing import Any

from fastapi import HTTPException


def encode_keyset_cursor(payload: dict[str, Any]) -> str:
    """Encode a keyset pagination payload into an opaque URL-safe cursor token."""
    raw = json.dumps(payload, separators=(",", ":"), sort_keys=True).encode("utf-8")
    return base64.urlsafe_b64encode(raw).decode("ascii")


def decode_keyset_cursor(cursor: str) -> dict[str, Any]:
    """Decode and validate an opaque keyset pagination cursor."""
    try:
        padded = cursor + "=" * (-len(cursor) % 4)
        decoded = base64.urlsafe_b64decode(padded.encode("ascii"))
        obj = json.loads(decoded.decode("utf-8"))
    except Exception as exc:
        raise HTTPException(status_code=400, detail="Invalid pagination cursor") from exc
    if not isinstance(obj, dict):
        raise HTTPException(status_code=400, detail="Invalid pagination cursor")
    return obj
