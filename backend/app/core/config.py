from __future__ import annotations

from functools import lru_cache
import os
from pathlib import Path
from typing import Any, Literal
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from cryptography.fernet import Fernet
from dotenv import load_dotenv
from fastapi import HTTPException
from pydantic import AliasChoices, Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

_ROOT_ENV = Path(__file__).resolve().parents[3] / ".env"

# Load local .env once if present (override=False so explicit OS env vars always win).
# Production containers without .env keep bare OS env defaults (env='production', fail-closed).
if _ROOT_ENV.exists():
    load_dotenv(_ROOT_ENV, override=False)
else:
    load_dotenv(override=False)

_DEV_EXAMPLE_FERNET_KEY = "K2i6yRAoH60UzGgcDCOn3LHIs63jiLYuljoyaf4IijQ="
_KNOWN_DEV_SECRET_MARKERS = (
    "dev-",
    "change-in-prod",
    "changeme",
    "test-secret",
    "placeholder",
)
_TRACKED_ENV_KEYS = frozenset(
    {
        "ENV",
        "DATABASE_URL",
        "REDIS_URL",
        "JWT_SECRET",
        "JWT_SECRET_KEY",
        "PII_ENCRYPTION_KEY",
        "QR_HMAC_SECRET",
        "ABHA_HMAC_SALT",
        "OTP_HMAC_SECRET",
        "PSEUDONYM_HMAC_SECRET",
        "PSEUDONYM_PREFIX",
        "CORS_ORIGINS",
        "AUTH_STUB_MODE",
        "DEMO_TIME_WARP",
        "MOCK_SMS",
        "SHADOW_MODE",
        "MO_DAILY_URGENT_CAP",
        "TIER2_MODEL_ENABLED",
        "BHASHINI_API_KEY",
        "BHASHINI_USER_ID",
        "MOCK_BHASHINI",
        "ROUTINE_DAILY_CAP",
        "DIGEST_FLUSH_INTERVAL_MINUTES",
        "RATE_LIMIT_FAIL_CLOSED",
        "MEDIA_STORAGE_DIR",
        "TWILIO_ACCOUNT_SID",
        "TWILIO_AUTH_TOKEN",
        "TWILIO_FROM_NUMBER",
        "STAGING_MASTER_OTP",
    }
)


def is_local_db_host(host: str | None) -> bool:
    """Return True when the PostgreSQL host is local dev or an internal Docker service."""
    if not host:
        return True
    lower = host.strip().lower()
    return (
        lower in {"localhost", "127.0.0.1", "::1", "postgres", "db"}
        or lower.endswith(".local")
        or lower.endswith(".internal")
    )


def normalize_async_database_url(raw_url: str) -> tuple[str, dict[str, Any]]:
    """Normalize local/Docker/Neon URLs for SQLAlchemy + asyncpg and return connect_args."""
    url = (raw_url or "").strip()
    if url.startswith("postgres://"):
        url = "postgresql+asyncpg://" + url[len("postgres://") :]
    elif url.startswith("postgresql://"):
        url = "postgresql+asyncpg://" + url[len("postgresql://") :]
    elif url.startswith("postgresql+psycopg://"):
        url = "postgresql+asyncpg://" + url[len("postgresql+psycopg://") :]
    elif url.startswith("postgresql+psycopg2://"):
        url = "postgresql+asyncpg://" + url[len("postgresql+psycopg2://") :]

    parsed = urlsplit(url)
    sslmode_val: str | None = None
    filtered_params: list[tuple[str, str]] = []
    for k, v in parse_qsl(parsed.query, keep_blank_values=True):
        kl = k.lower()
        if kl == "sslmode":
            sslmode_val = v.strip().lower()
            continue
        if kl == "channel_binding":
            # asyncpg rejects channel_binding/sslmode query kwargs; handle TLS via connect_args.
            continue
        filtered_params.append((k, v))

    use_ssl = False
    if sslmode_val == "disable":
        use_ssl = False
    elif sslmode_val in {"require", "verify-ca", "verify-full", "prefer", "allow"}:
        use_ssl = True
    elif not is_local_db_host(parsed.hostname):
        use_ssl = True

    clean_url = urlunsplit(
        (parsed.scheme, parsed.netloc, parsed.path, urlencode(filtered_params), parsed.fragment)
    )
    return clean_url, ({"ssl": True} if use_ssl else {})


def normalize_sync_database_url(raw_url: str) -> str:
    """Normalize local/Docker/Neon URLs for synchronous SQLAlchemy / Alembic (psycopg)."""
    url = (raw_url or "").strip()
    if url.startswith("postgres://"):
        url = "postgresql+psycopg://" + url[len("postgres://") :]
    elif url.startswith("postgresql://"):
        url = "postgresql+psycopg://" + url[len("postgresql://") :]
    elif url.startswith("postgresql+asyncpg://"):
        url = "postgresql+psycopg://" + url[len("postgresql+asyncpg://") :]
    elif url.startswith("postgresql+psycopg2://"):
        url = "postgresql+psycopg://" + url[len("postgresql+psycopg2://") :]

    parsed = urlsplit(url)
    params = parse_qsl(parsed.query, keep_blank_values=True)
    has_sslmode = any(k.lower() == "sslmode" for k, _ in params)
    if not is_local_db_host(parsed.hostname):
        if not has_sslmode:
            params.append(("sslmode", "require"))
    else:
        params = [(k, v) for k, v in params if k.lower() not in {"sslmode", "channel_binding"}]

    return urlunsplit(
        (parsed.scheme, parsed.netloc, parsed.path, urlencode(params), parsed.fragment)
    )


def _is_weak_or_dev_secret(value: str, *, min_len: int = 32) -> bool:
    cleaned = (value or "").strip()
    if len(cleaned) < min_len:
        return True
    lower = cleaned.lower()
    if any(marker in lower for marker in _KNOWN_DEV_SECRET_MARKERS):
        return True
    return len(set(cleaned)) < 8


class Settings(BaseSettings):
    """Centralized, fail-closed PoshanSetu backend runtime configuration."""

    model_config = SettingsConfigDict(
        env_file=None,
        extra="ignore",
        case_sensitive=False,
    )

    env: Literal["development", "staging", "production", "demo"] = "production"
    database_url: str = "postgresql+asyncpg://poshan:poshan_dev@localhost:5432/poshan_setu"
    redis_url: str = "redis://localhost:6379/0"

    jwt_secret: str = Field(
        default="dev-change-in-prod-jwt-secret",
        validation_alias=AliasChoices("JWT_SECRET", "JWT_SECRET_KEY"),
    )
    pii_encryption_key: str = ""
    qr_hmac_secret: str = "dev-qr-hmac-secret-key"
    abha_hmac_salt: str = "dev-abha-hmac-salt"
    otp_hmac_secret: str = "dev-otp-hmac-secret-change-in-production"
    pseudonym_hmac_secret: str = "dev-pseudonym-hmac-secret-change-in-production"
    pseudonym_prefix: str = "PS-GDC-"

    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    auth_stub_mode: bool = False
    demo_time_warp: bool = False
    mock_sms: bool = False
    shadow_mode: bool = False
    mo_daily_urgent_cap: int = Field(default=5, ge=1, le=500)
    tier2_model_enabled: str = "shadow_only"

    bhashini_api_key: str = ""
    bhashini_user_id: str = ""
    mock_bhashini: bool = True
    routine_daily_cap: int = Field(default=3, ge=1, le=100)
    digest_flush_interval_minutes: int = Field(default=240, ge=1, le=1440)
    rate_limit_fail_closed: bool = True
    media_storage_dir: str = str(Path(__file__).resolve().parents[2] / "data" / "media_store")
    twilio_account_sid: str = ""
    twilio_auth_token: str = ""
    twilio_from_number: str = ""
    staging_master_otp: str = ""

    @field_validator("env", mode="before")
    @classmethod
    def _normalize_env(cls, v: object) -> str:
        raw = str(v or "production").strip().lower()
        return raw

    @property
    def cors_origin_list(self) -> list[str]:
        raw = (self.cors_origins or "").strip()
        if not raw:
            return []
        if raw.startswith("["):
            import json

            parsed = json.loads(raw)
            return [str(item).strip().rstrip("/") for item in parsed if str(item).strip().rstrip("/")]
        return [part.strip().rstrip("/") for part in raw.split(",") if part.strip().rstrip("/")]

    @property
    def async_database_url_and_connect_args(self) -> tuple[str, dict[str, Any]]:
        return normalize_async_database_url(self.database_url)

    @property
    def sync_database_url(self) -> str:
        return normalize_sync_database_url(self.database_url)


@lru_cache(maxsize=8)
def _cached_settings(env_snapshot: tuple[tuple[str, str], ...]) -> Settings:
    del env_snapshot
    return Settings()


def get_settings() -> Settings:
    """Return reactive cached Settings synchronized with current os.environ overrides."""
    snapshot = tuple(
        sorted(
            (k.upper(), v)
            for k, v in os.environ.items()
            if k.upper() in _TRACKED_ENV_KEYS
        )
    )
    return _cached_settings(snapshot)


def clear_settings_cache() -> None:
    _cached_settings.cache_clear()


def validate_runtime_security(settings: Settings | None = None) -> Settings:
    """Fail closed when running staging/production with dev defaults, weak keys, or unsafe flags."""
    cfg = settings or get_settings()

    if cfg.env in {"production", "staging"}:
        failures: list[str] = []

        for field_name, secret_val in (
            ("JWT_SECRET", cfg.jwt_secret),
            ("QR_HMAC_SECRET", cfg.qr_hmac_secret),
            ("ABHA_HMAC_SALT", cfg.abha_hmac_salt),
            ("OTP_HMAC_SECRET", cfg.otp_hmac_secret),
            ("PSEUDONYM_HMAC_SECRET", cfg.pseudonym_hmac_secret),
        ):
            if _is_weak_or_dev_secret(secret_val):
                failures.append(
                    f"{field_name} must be a non-dev cryptographic secret of at least 32 characters"
                )

        if not cfg.pii_encryption_key or cfg.pii_encryption_key.strip() == _DEV_EXAMPLE_FERNET_KEY:
            failures.append(
                "PII_ENCRYPTION_KEY must be set to a freshly generated production Fernet key"
            )
        else:
            try:
                Fernet(cfg.pii_encryption_key.strip().encode("utf-8"))
            except Exception as exc:
                failures.append(f"PII_ENCRYPTION_KEY is not a valid Fernet key: {exc}")

        if cfg.auth_stub_mode:
            failures.append("AUTH_STUB_MODE must be false in staging/production")
        if cfg.demo_time_warp:
            failures.append("DEMO_TIME_WARP must be false in staging/production")
        if cfg.mock_sms:
            failures.append("MOCK_SMS must be false in staging/production")

        origins = cfg.cors_origin_list
        if not origins or "*" in origins:
            failures.append(
                "CORS_ORIGINS must specify explicit origins without '*' in staging/production"
            )

        if failures:
            raise RuntimeError(
                f"Fail-closed security check failed for ENV={cfg.env}: " + "; ".join(failures)
            )

    return cfg


def require_demo_mode() -> None:
    """Call-time defense-in-depth guard ensuring demo routes return 404 outside ENV=demo."""
    if get_settings().env != "demo":
        raise HTTPException(status_code=404, detail="Not found")
