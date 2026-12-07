from __future__ import annotations

from datetime import datetime, timezone
from typing import Any


def normalize_event(
    raw: dict[str, Any],
    *,
    tenant_id: str,
    source_ref: str,
) -> dict[str, Any] | None:
    """Convert one Suricata EVE object to the API's tenant-scoped event shape."""
    if not isinstance(raw, dict):
        return None

    event_type = raw.get("event_type")
    timestamp = raw.get("timestamp")
    if not isinstance(event_type, str) or not event_type.strip():
        return None
    if not isinstance(timestamp, str):
        return None

    try:
        occurred_at = datetime.fromisoformat(timestamp.replace("Z", "+00:00"))
    except ValueError:
        return None

    if occurred_at.tzinfo is None:
        occurred_at = occurred_at.replace(tzinfo=timezone.utc)
    occurred_at = occurred_at.astimezone(timezone.utc)

    alert = raw.get("alert")
    if not isinstance(alert, dict):
        alert = {}

    severity = alert.get("severity")
    if isinstance(severity, bool) or not isinstance(severity, int):
        severity = None

    def optional_int(value: Any) -> int | None:
        return value if isinstance(value, int) and not isinstance(value, bool) else None

    def optional_string(value: Any) -> str | None:
        return value if isinstance(value, str) else None

    return {
        "tenant_id": tenant_id,
        "source_ref": source_ref,
        "occurred_at": occurred_at,
        "event_type": event_type.strip(),
        "src_ip": optional_string(raw.get("src_ip")),
        "src_port": optional_int(raw.get("src_port")),
        "dest_ip": optional_string(raw.get("dest_ip")),
        "dest_port": optional_int(raw.get("dest_port")),
        "protocol": optional_string(raw.get("proto")),
        "alert_signature": optional_string(alert.get("signature")),
        "alert_severity": severity,
        "raw_event": raw,
    }
