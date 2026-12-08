from __future__ import annotations

import re
from typing import Any
from pydantic import BaseModel

_PSEUDONYM_TOKEN_RE = re.compile(r"\bPS-[A-Za-z0-9-]+\b")
_INDIAN_MOBILE_RE = re.compile(r"(?<!\d)(?:\+?91[\s-]?)?[6-9]\d{9}(?!\d)")
_ABHA_14_RAW_RE = re.compile(r"(?<!\d)\d{14}(?!\d)")
_ABHA_HYPHENATED_RE = re.compile(r"\b\d{2}-\d{4}-\d{4}-\d{4}\b")


def assert_no_pii_in_text(value: str, field_name: str = "text") -> None:
    """Reject raw 10-digit Indian mobile numbers or 14-digit ABHA numbers."""
    scrubbed = _PSEUDONYM_TOKEN_RE.sub("", value)
    if _INDIAN_MOBILE_RE.search(scrubbed):
        raise ValueError(f"PII_LEAK_BLOCKED: mobile number detected in {field_name}")
    if _ABHA_14_RAW_RE.search(scrubbed) or _ABHA_HYPHENATED_RE.search(scrubbed):
        raise ValueError(f"PII_LEAK_BLOCKED: ABHA identifier detected in {field_name}")


def sanitize_notification_text(value: str, field_name: str = "text") -> str:
    """Validate notification text against the PII firewall and return the validated string."""
    assert_no_pii_in_text(value, field_name=field_name)
    return value


def assert_no_pii_in_template_vars(template_vars: BaseModel | dict[str, Any]) -> None:
    """Validate every string field in template vars against the PII regex firewall."""
    data = template_vars.model_dump() if isinstance(template_vars, BaseModel) else dict(template_vars)
    for key, val in data.items():
        if isinstance(val, str) and val:
            assert_no_pii_in_text(val, field_name=key)
