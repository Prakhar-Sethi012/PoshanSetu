from datetime import datetime
import hashlib
import hmac
import secrets
from typing import Any
from fastapi import HTTPException
import jwt
from app.core.config import get_settings
from app.shared.clock import get_now
from app.shared.enums import Role

MPIN_PBKDF2_ITERATIONS = 100_000
OFFLINE_VERIFIER_ITERATIONS = 100_000
ACCESS_TOKEN_TTL_SECONDS = 15 * 60
REFRESH_TOKEN_TTL_DAYS = 7


def _get_jwt_secret() -> str:
    return get_settings().jwt_secret


def hash_mpin(mpin: str, salt_hex: str | None = None) -> tuple[str, str]:
    """Hash a 4-digit MPIN using PBKDF2-HMAC-SHA256 with a 16-byte random hex salt."""
    salt = salt_hex or secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256",
        mpin.encode("utf-8"),
        bytes.fromhex(salt),
        MPIN_PBKDF2_ITERATIONS,
    ).hex()
    return digest, salt


def verify_mpin(mpin: str, mpin_hash: str, mpin_salt: str) -> bool:
    computed_hash, _ = hash_mpin(mpin, mpin_salt)
    return hmac.compare_digest(computed_hash, mpin_hash)


def derive_offline_verifier(mpin: str, mpin_salt: str) -> str:
    """Derive a domain-separated PBKDF2 verifier for PWA offline unlock without leaking server mpin_hash."""
    return hashlib.pbkdf2_hmac(
        "sha256",
        f"poshan-setu-offline-pwa-v1:{mpin}".encode("utf-8"),
        bytes.fromhex(mpin_salt),
        OFFLINE_VERIFIER_ITERATIONS,
    ).hex()


def create_access_token(
    *,
    user_id: str,
    role: Role,
    awc_id: str | None = None,
    village_lgd_code: str | None = None,
    sector_id: str | None = None,
    block_id: str | None = None,
    phc_id: str | None = None,
    district_id: str | None = None,
) -> tuple[str, int]:
    now = get_now()
    iat = int(now.timestamp())
    exp = iat + ACCESS_TOKEN_TTL_SECONDS
    scope_map = {
        Role.AWW: awc_id,
        Role.ASHA: village_lgd_code,
        Role.SUPERVISOR: sector_id,
        Role.CDPO: block_id,
        Role.PHC_MO: phc_id,
        Role.DPO: district_id,
        Role.BENEFICIARY: user_id,
    }
    payload: dict[str, Any] = {
        "sub": user_id,
        "role": role.value,
        "scope_id": scope_map.get(role) or "",
        "awc_id": awc_id,
        "village_lgd_code": village_lgd_code,
        "sector_id": sector_id,
        "block_id": block_id,
        "phc_id": phc_id,
        "district_id": district_id,
        "iat": iat,
        "exp": exp,
    }
    token = jwt.encode(payload, _get_jwt_secret(), algorithm="HS256")
    return token, ACCESS_TOKEN_TTL_SECONDS


def decode_access_token(token: str) -> dict[str, Any]:
    try:
        claims = jwt.decode(
            token,
            _get_jwt_secret(),
            algorithms=["HS256"],
            options={"verify_exp": False, "verify_iat": False, "verify_nbf": False},
        )
    except jwt.InvalidTokenError as exc:
        raise HTTPException(status_code=401, detail="Invalid access token") from exc

    now_ts = int(get_now().timestamp())
    iat = claims.get("iat")
    if isinstance(iat, (int, float)) and int(iat) > now_ts + 5:
        raise HTTPException(status_code=401, detail="Invalid access token")
    exp = claims.get("exp")
    if not isinstance(exp, (int, float)) or now_ts >= int(exp):
        raise HTTPException(status_code=401, detail="Access token expired")
    if not claims.get("sub") or not claims.get("role"):
        raise HTTPException(status_code=401, detail="Malformed access token claims")
    return claims


def generate_refresh_token() -> str:
    return secrets.token_urlsafe(32)


def hash_refresh_token(raw_token: str) -> str:
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


def refresh_expiry_from_now(now: datetime | None = None) -> datetime:
    from datetime import timedelta

    base = now or get_now()
    return base + timedelta(days=REFRESH_TOKEN_TTL_DAYS)
