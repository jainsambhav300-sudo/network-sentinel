from __future__ import annotations

from collections import defaultdict, deque
from datetime import datetime, timezone
import hashlib
import hmac
import json
from typing import Any, Callable

from fastapi import APIRouter, HTTPException, Request
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.eve import normalize_event
from app.models import SecurityEvent, Sensor


MAX_SENSOR_PAYLOAD_BYTES = 1_048_576
MAX_SENSOR_EVENTS_PER_REQUEST = 500
RATE_LIMIT_WINDOW_SECONDS = 60
RATE_LIMIT_REQUESTS = 60


class SensorRateLimiter:
    def __init__(self) -> None:
        self._requests: dict[str, deque[float]] = defaultdict(deque)

    def allowed(self, key: str, now: float) -> bool:
        requests = self._requests[key]
        cutoff = now - RATE_LIMIT_WINDOW_SECONDS
        while requests and requests[0] <= cutoff:
            requests.popleft()
        if len(requests) >= RATE_LIMIT_REQUESTS:
            return False
        requests.append(now)
        return True


def _event_key(sensor_id: str, raw_event: dict[str, Any]) -> str:
    canonical = json.dumps(
        raw_event,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    ).encode("utf-8")
    return hashlib.sha256(sensor_id.encode("utf-8") + b"\0" + canonical).hexdigest()


def create_sensor_router(
    session_factory: Callable[..., Session],
    *,
    rate_limiter: SensorRateLimiter | None = None,
) -> APIRouter:
    router = APIRouter()
    limiter = rate_limiter or SensorRateLimiter()

    @router.post("/ingest/sensors/{sensor_id}/events")
    async def ingest_sensor_events(sensor_id: str, request: Request) -> dict[str, Any]:
        if len(sensor_id) > 128 or not sensor_id:
            raise HTTPException(status_code=404, detail="sensor not found")

        client_host = request.client.host if request.client else "unknown"
        if not limiter.allowed(f"{sensor_id}:{client_host}", datetime.now().timestamp()):
            raise HTTPException(status_code=429, detail="sensor ingestion rate limit exceeded")

        content_length = request.headers.get("content-length")
        if content_length and content_length.isdigit() and int(content_length) > MAX_SENSOR_PAYLOAD_BYTES:
            raise HTTPException(status_code=413, detail="sensor payload is too large")
        sensor_key = request.headers.get("x-sensor-key")
        if not sensor_key:
            raise HTTPException(status_code=401, detail="sensor authentication required")

        body = bytearray()
        async for chunk in request.stream():
            if len(body) + len(chunk) > MAX_SENSOR_PAYLOAD_BYTES:
                raise HTTPException(status_code=413, detail="sensor payload is too large")
            body.extend(chunk)

        with session_factory() as session:
            sensor = session.get(Sensor, sensor_id)
            if sensor is None or not sensor.is_active:
                raise HTTPException(status_code=401, detail="sensor authentication failed")
            supplied_hash = hashlib.sha256(sensor_key.encode("utf-8")).hexdigest()
            if not hmac.compare_digest(supplied_hash, sensor.credential_hash):
                raise HTTPException(status_code=401, detail="sensor authentication failed")

            try:
                payload = json.loads(body)
            except (json.JSONDecodeError, UnicodeDecodeError):
                raise HTTPException(status_code=422, detail="sensor payload must be valid JSON") from None

            events = payload if isinstance(payload, list) else [payload]
            if not events or len(events) > MAX_SENSOR_EVENTS_PER_REQUEST:
                raise HTTPException(status_code=422, detail="sensor payload must contain 1-500 events")
            if not all(isinstance(event, dict) for event in events):
                raise HTTPException(status_code=422, detail="sensor events must be JSON objects")

            normalized: list[tuple[str, dict[str, Any]]] = []
            for index, raw_event in enumerate(events):
                event_key = _event_key(sensor.sensor_id, raw_event)
                event = normalize_event(
                    raw_event,
                    tenant_id=sensor.tenant_id,
                    source_ref=event_key,
                )
                if event is None:
                    raise HTTPException(
                        status_code=422,
                        detail=f"sensor event at index {index} is invalid",
                    )
                event.pop("source_ref", None)
                normalized.append((event_key, event))

            accepted = 0
            duplicates = 0
            for event_key, event in normalized:
                exists = session.scalar(
                    select(SecurityEvent.id).where(
                        SecurityEvent.tenant_id == sensor.tenant_id,
                        SecurityEvent.event_key == event_key,
                    )
                )
                if exists is not None:
                    duplicates += 1
                    continue
                session.add(SecurityEvent(event_key=event_key, **event))
                accepted += 1

            sensor.last_seen_at = datetime.now(timezone.utc)
            session.commit()

        return {
            "sensor_id": sensor_id,
            "accepted": accepted,
            "duplicates": duplicates,
            "rejected": 0,
        }

    return router
