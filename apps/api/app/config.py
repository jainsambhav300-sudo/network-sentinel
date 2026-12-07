from dataclasses import dataclass
import os
from pathlib import Path


@dataclass(frozen=True)
class Settings:
    database_url: str
    tenant_id: str
    eve_log_path: Path
    ingest_interval: float
    eve_source_id: str = "local"

    @classmethod
    def from_env(cls) -> "Settings":
        tenant_id = os.getenv("DEMO_TENANT_ID", "local-demo").strip()
        if not tenant_id or len(tenant_id) > 80 or any(char not in "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789._-" for char in tenant_id):
            raise ValueError("DEMO_TENANT_ID must be 1-80 safe identifier characters")

        interval = float(os.getenv("EVE_INGEST_INTERVAL_SECONDS", "1"))
        if interval < 0.2 or interval > 60:
            raise ValueError("EVE_INGEST_INTERVAL_SECONDS must be between 0.2 and 60")

        return cls(
            database_url=os.getenv("DATABASE_URL", "sqlite:///./network_sentinel.db"),
            tenant_id=tenant_id,
            eve_log_path=Path(os.getenv("EVE_LOG_PATH", "/var/log/suricata/eve.json")),
            ingest_interval=interval,
            eve_source_id=os.getenv("EVE_SOURCE_ID", "local"),
        )
