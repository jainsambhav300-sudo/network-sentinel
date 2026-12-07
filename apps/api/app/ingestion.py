import hashlib
import json
from pathlib import Path
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from app.eve import normalize_event
from app.models import IngestionCursor, SecurityEvent


def ingest_eve_file(
    session_factory: sessionmaker[Session],
    *,
    tenant_id: str,
    path: Path,
    source_id: str | None = None,
) -> int:
    """Ingest complete EVE JSON lines, resuming from a durable tenant-scoped cursor."""
    if not path.is_file():
        return 0

    source_id = source_id or str(path.resolve())
    inserted = 0
    with session_factory.begin() as session:
        cursor = session.get(IngestionCursor, (tenant_id, source_id))
        if cursor is None:
            cursor = IngestionCursor(tenant_id=tenant_id, source_id=source_id, byte_offset=0)
            session.add(cursor)
            session.flush()

        if path.stat().st_size < cursor.byte_offset:
            cursor.byte_offset = 0

        with path.open("rb") as event_file:
            event_file.seek(cursor.byte_offset)
            while True:
                line_offset = event_file.tell()
                line = event_file.readline()
                if not line or not line.endswith(b"\n"):
                    break

                next_offset = event_file.tell()
                try:
                    raw: Any = json.loads(line)
                except (json.JSONDecodeError, UnicodeDecodeError):
                    cursor.byte_offset = next_offset
                    continue

                event_key = hashlib.sha256(
                    source_id.encode("utf-8") + b"\0" + str(line_offset).encode("ascii") + b"\0" + line
                ).hexdigest()
                event = normalize_event(raw, tenant_id=tenant_id, source_ref=event_key)
                if event is not None:
                    event.pop("source_ref", None)
                    exists = session.scalar(
                        select(SecurityEvent.id).where(
                            SecurityEvent.tenant_id == tenant_id,
                            SecurityEvent.event_key == event_key,
                        )
                    )
                    if exists is None:
                        session.add(SecurityEvent(event_key=event_key, **event))
                        inserted += 1

                cursor.byte_offset = next_offset

    return inserted
