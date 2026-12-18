from dataclasses import dataclass
import os
from pathlib import Path
from urllib.parse import urlsplit

from sqlalchemy.engine import make_url

RUNTIME_ROLE_NAME = "network_sentinel_runtime"
MIGRATION_ROLE_NAME = "network_sentinel_migrator"


def _normalize_database_url(url: str, variable: str) -> str:
    # Managed PostgreSQL providers commonly supply a plain or legacy URI.
    # Preserve the encoded password and all TLS/query options exactly.
    scheme, separator, remainder = url.partition("://")
    if not separator or scheme not in {"postgres", "postgresql", "postgresql+psycopg"}:
        raise ValueError(f"{variable} must be a PostgreSQL connection URL")
    return f"postgresql+psycopg://{remainder}"


def migration_database_url_from_env() -> str:
    url = os.getenv("MIGRATION_DATABASE_URL")
    if not url:
        raise ValueError("MIGRATION_DATABASE_URL is required to run database migrations")
    url = _normalize_database_url(url, "MIGRATION_DATABASE_URL")
    try:
        parsed = make_url(url)
    except Exception:
        raise ValueError("MIGRATION_DATABASE_URL is invalid") from None
    if parsed.username != MIGRATION_ROLE_NAME:
        raise ValueError("MIGRATION_DATABASE_URL must use the migration database role")
    return url


@dataclass(frozen=True)
class Settings:
    database_url: str
    tenant_id: str
    eve_log_path: Path
    ingest_interval: float
    eve_source_id: str = "local"
    web_origins: frozenset[str] = frozenset(
        {"http://localhost:3000", "http://127.0.0.1:3000"}
    )
    session_cookie_secure: bool = False
    session_ttl_seconds: int = 8 * 60 * 60

    @property
    def session_cookie_name(self) -> str:
        return "__Host-ns_session" if self.session_cookie_secure else "ns_session"

    @classmethod
    def from_env(cls) -> "Settings":
        database_url = os.getenv("DATABASE_URL")
        if not database_url:
            raise ValueError("DATABASE_URL is required for API runtime")
        database_url = _normalize_database_url(database_url, "DATABASE_URL")
        try:
            parsed_database_url = make_url(database_url)
        except Exception:
            raise ValueError("DATABASE_URL is invalid") from None
        if parsed_database_url.username != RUNTIME_ROLE_NAME:
            raise ValueError("DATABASE_URL must use the runtime database role")

        tenant_id = os.getenv("DEMO_TENANT_ID", "local-demo").strip()
        if not tenant_id or len(tenant_id) > 80 or any(
            char
            not in "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789._-"
            for char in tenant_id
        ):
            raise ValueError("DEMO_TENANT_ID must be 1-80 safe identifier characters")

        try:
            interval = float(os.getenv("EVE_INGEST_INTERVAL_SECONDS", "1"))
        except ValueError:
            raise ValueError("EVE_INGEST_INTERVAL_SECONDS must be numeric") from None
        if interval < 0.2 or interval > 60:
            raise ValueError("EVE_INGEST_INTERVAL_SECONDS must be between 0.2 and 60")

        app_env = os.getenv("APP_ENV", "development").strip().lower()
        if app_env not in {"development", "staging", "production"}:
            raise ValueError("APP_ENV must be development, staging, or production")
        origins = frozenset(
            origin.strip().rstrip("/")
            for origin in os.getenv(
                "WEB_ORIGINS",
                "http://localhost:3000,http://127.0.0.1:3000",
            ).split(",")
            if origin.strip()
        )
        if not origins:
            raise ValueError("WEB_ORIGINS must contain at least one origin")
        for origin in origins:
            parsed_origin = urlsplit(origin)
            if (
                parsed_origin.scheme not in {"http", "https"}
                or not parsed_origin.netloc
                or parsed_origin.path
                or parsed_origin.query
                or parsed_origin.fragment
            ):
                raise ValueError("WEB_ORIGINS must contain only HTTP(S) origins")
        cookie_secure = app_env != "development"
        if cookie_secure and any(not origin.startswith("https://") for origin in origins):
            raise ValueError("Non-development WEB_ORIGINS must use HTTPS")

        return cls(
            database_url=database_url,
            tenant_id=tenant_id,
            eve_log_path=Path(os.getenv("EVE_LOG_PATH", "/var/log/suricata/eve.json")),
            ingest_interval=interval,
            eve_source_id=os.getenv("EVE_SOURCE_ID", "local"),
            web_origins=origins,
            session_cookie_secure=cookie_secure,
        )
