import base64
import hashlib
import hmac
from app.core.config import get_settings
import re
from cryptography.fernet import Fernet


def _get_fernet() -> Fernet:
    settings = get_settings()
    raw_key = settings.pii_encryption_key.strip()
    if not raw_key:
        if settings.env in {"production", "staging"}:
            raise RuntimeError("PII_ENCRYPTION_KEY is required in staging/production")
        raw_key = "dev-32-byte-fernet-key-placeholder"
    try:
        return Fernet(raw_key.encode("utf-8"))
    except Exception as exc:
        if settings.env in {"production", "staging"}:
            raise RuntimeError("Invalid PII_ENCRYPTION_KEY in staging/production") from exc
        derived = base64.urlsafe_b64encode(hashlib.sha256(raw_key.encode("utf-8")).digest())
        return Fernet(derived)


def encrypt_pii(plaintext: str) -> str:
    """Encrypt plaintext PII using Fernet (AES-128-CBC + HMAC-SHA256)."""
    return _get_fernet().encrypt(plaintext.encode("utf-8")).decode("utf-8")


def decrypt_pii(ciphertext: str | bytes | memoryview) -> str:
    """Decrypt Fernet-encrypted PII bytes or token string."""
    if isinstance(ciphertext, memoryview):
        token_bytes = bytes(ciphertext)
    elif isinstance(ciphertext, bytes):
        token_bytes = ciphertext
    else:
        token_bytes = ciphertext.encode("utf-8")
    return _get_fernet().decrypt(token_bytes).decode("utf-8")


def hmac_abha(abha_raw: str) -> str:
    """Salted HMAC-SHA256 over normalized ABHA digits."""
    normalized = re.sub(r"[\s-]+", "", abha_raw.strip())
    salt = get_settings().abha_hmac_salt.encode("utf-8")
    return hmac.new(salt, normalized.encode("utf-8"), hashlib.sha256).hexdigest()


def mask_abha_display(abha_raw: str) -> str:
    """Return a masked display representation of an ABHA ID showing at most last 4 chars."""
    normalized = re.sub(r"[\s-]+", "", abha_raw.strip())
    if len(normalized) <= 4:
        return "XXXX"
    return f"XX-XXXX-XXXX-{normalized[-4:]}"


def hmac_aadhaar(aadhaar_raw: str) -> str:
    """Domain-separated salted HMAC-SHA256 over normalized Aadhaar digits (never stores raw ID)."""
    normalized = re.sub(r"[\s-]+", "", aadhaar_raw.strip())
    salt = f"aadhaar:{get_settings().abha_hmac_salt}".encode("utf-8")
    return hmac.new(salt, normalized.encode("utf-8"), hashlib.sha256).hexdigest()


def mask_aadhaar_last4(aadhaar_raw: str) -> str:
    """Return last 4 digits of an Aadhaar number for masked verification display."""
    normalized = re.sub(r"[\s-]+", "", aadhaar_raw.strip())
    if len(normalized) < 4:
        raise ValueError("Aadhaar input must contain at least 4 digits")
    return normalized[-4:]


def compute_phonetic_surname(full_name: str) -> str:
    """Compute Soundex key over the surname token for Splink phonetic blocking."""
    tokens = [re.sub(r"[^A-Za-z]", "", t).upper() for t in full_name.strip().split()]
    tokens = [t for t in tokens if t]
    if not tokens:
        return "0000"
    surname = tokens[-1]
    mapping = {
        **dict.fromkeys("BFPV", "1"),
        **dict.fromkeys("CGJKQSXZ", "2"),
        **dict.fromkeys("DT", "3"),
        "L": "4",
        **dict.fromkeys("MN", "5"),
        "R": "6",
    }
    first = surname[0]
    encoded = [first]
    prev_code = mapping.get(first, "")
    for ch in surname[1:]:
        code = mapping.get(ch, "")
        if code and code != prev_code:
            encoded.append(code)
        if code or ch not in "HWY":
            prev_code = code
        if len(encoded) == 4:
            break
    return "".join(encoded).ljust(4, "0")[:4]
