import asyncio
from contextlib import asynccontextmanager
from datetime import datetime, timedelta, timezone
import logging
from pathlib import Path
from typing import Any, Callable

from fastapi import Depends, FastAPI, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session, sessionmaker

from app.auth import create_auth_router
from app.config import Settings
from app.database import Base, build_engine, build_session_factory
from app.ingestion import ingest_eve_file
from app.models import SecurityEvent, UserAccount
from app.sensor_ingestion import create_sensor_router


logger = logging.getLogger("network_sentinel.api")
SEVERITY_NAMES = {1: "critical", 2: "high", 3: "medium", 4: "low"}
DEMO_RULE_SIGNATURE_IDS = {1000001}


def _as_utc(value: datetime | None) -> datetime | None:
    if value is None:
        return None
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


def _event_payload(event: SecurityEvent, *, include_raw: bool = False) -> dict[str, Any]:
    raw_event = event.raw_event if isinstance(event.raw_event, dict) else {}
    alert = raw_event.get("alert")
    alert = alert if isinstance(alert, dict) else {}
    metadata = {
        key: value
        for key, value in {
            "flow_id": raw_event.get("flow_id"),
            "direction": raw_event.get("direction"),
            "packet_source": raw_event.get("pkt_src"),
            "community_id": raw_event.get("community_id"),
            "interface": raw_event.get("in_iface"),
            "transaction_id": raw_event.get("tx_id"),
            "app_protocol": raw_event.get("app_proto"),
        }.items()
        if value is not None and value != ""
    }
    alert_metadata = {
        key: value
        for key, value in {
            "gid": alert.get("gid"),
            "signature_id": alert.get("signature_id"),
            "revision": alert.get("rev"),
            "category": alert.get("category"),
            "action": alert.get("action"),
        }.items()
        if value is not None and value != ""
    }
    if alert_metadata:
        metadata["alert"] = alert_metadata
    payload = {
        "id": event.id,
        "timestamp": _as_utc(event.occurred_at),
        "event_type": event.event_type,
        "src_ip": event.src_ip,
        "src_port": event.src_port,
        "dest_ip": event.dest_ip,
        "dest_port": event.dest_port,
        "protocol": event.protocol,
        "severity": event.alert_severity,
        "severity_label": SEVERITY_NAMES.get(event.alert_severity),
        "signature": event.alert_signature,
        "metadata": metadata,
        "is_demo": alert.get("signature_id") in DEMO_RULE_SIGNATURE_IDS,
    }
    if include_raw:
        payload["raw_event"] = raw_event
    return payload


def create_app(
    *,
    settings: Settings,
    session_factory: sessionmaker[Session],
    start_ingestor: bool = True,
) -> FastAPI:
    @asynccontextmanager
    async def lifespan(_: FastAPI):
        async def poll_eve_file() -> None:
            while True:
                try:
                    await asyncio.to_thread(
                        ingest_eve_file,
                        session_factory,
                        tenant_id=settings.tenant_id,
                        path=settings.eve_log_path,
                        source_id=settings.eve_source_id,
                    )
                except Exception:
                    logger.exception("EVE ingestion pass failed")
                await asyncio.sleep(settings.ingest_interval)

        worker: asyncio.Task[None] | None = None
        if start_ingestor:
            await asyncio.to_thread(
                ingest_eve_file,
                session_factory,
                tenant_id=settings.tenant_id,
                path=settings.eve_log_path,
                source_id=settings.eve_source_id,
            )
            worker = asyncio.create_task(poll_eve_file())
        try:
            yield
        finally:
            if worker is not None:
                worker.cancel()
                try:
                    await worker
                except asyncio.CancelledError:
                    pass

    app = FastAPI(title="Network Sentinel API", version="0.1.0", lifespan=lifespan)

    def get_session():
        with session_factory() as session:
            yield session

    auth_router, _, require_roles = create_auth_router(settings, get_session)
    app.include_router(auth_router, prefix="/api")
    app.include_router(create_sensor_router(session_factory), prefix="/api")

    @app.get("/healthz")
    def healthz(session: Session = Depends(get_session)) -> dict[str, str]:
        try:
            # A reachable but unmigrated database is not a working application.
            # LIMIT 0 validates table/column access without reading telemetry.
            for table in Base.metadata.sorted_tables:
                session.execute(select(table).limit(0))
        except Exception as exc:
            raise HTTPException(status_code=503, detail="database not ready") from exc
        return {"status": "ok"}

    @app.get("/api/dashboard")
    def dashboard(
        session: Session = Depends(get_session),
        _: UserAccount = Depends(require_roles("administrator", "analyst", "viewer")),
    ) -> dict[str, Any]:
        tenant_filter = SecurityEvent.tenant_id == settings.tenant_id
        total_events = session.scalar(
            select(func.count()).select_from(SecurityEvent).where(tenant_filter)
        ) or 0
        alert_filter = tenant_filter & (SecurityEvent.event_type == "alert")
        alert_count = session.scalar(
            select(func.count()).select_from(SecurityEvent).where(alert_filter)
        ) or 0
        demo_signature_id = SecurityEvent.raw_event["alert"]["signature_id"].as_integer()
        demo_alert_count = session.scalar(
            select(func.count())
            .select_from(SecurityEvent)
            .where(alert_filter, demo_signature_id.in_(DEMO_RULE_SIGNATURE_IDS))
        ) or 0
        critical_count = session.scalar(
            select(func.count())
            .select_from(SecurityEvent)
            .where(alert_filter, SecurityEvent.alert_severity == 1)
        ) or 0

        severity_rows = session.execute(
            select(SecurityEvent.alert_severity, func.count())
            .where(alert_filter)
            .group_by(SecurityEvent.alert_severity)
        ).all()
        severity_counts = {name: 0 for name in SEVERITY_NAMES.values()}
        for severity, count in severity_rows:
            name = SEVERITY_NAMES.get(severity)
            if name is not None:
                severity_counts[name] = count

        source_ips = select(SecurityEvent.src_ip.label("ip")).where(
            tenant_filter, SecurityEvent.src_ip.is_not(None)
        )
        destination_ips = select(SecurityEvent.dest_ip.label("ip")).where(
            tenant_filter, SecurityEvent.dest_ip.is_not(None)
        )
        unique_assets = len(session.scalars(source_ips.union(destination_ips)).all())

        now = datetime.now(timezone.utc)
        first_hour = now.replace(minute=0, second=0, microsecond=0) - timedelta(hours=23)
        recent_events = session.scalars(
            select(SecurityEvent)
            .where(tenant_filter, SecurityEvent.occurred_at >= first_hour)
            .order_by(SecurityEvent.occurred_at.asc())
        ).all()
        counts_by_hour = {first_hour + timedelta(hours=i): 0 for i in range(24)}
        for event in recent_events:
            occurred_at = _as_utc(event.occurred_at)
            if occurred_at is None:
                continue
            bucket = occurred_at.replace(minute=0, second=0, microsecond=0)
            if bucket in counts_by_hour:
                counts_by_hour[bucket] += 1
        event_activity = [
            {"hour": bucket.isoformat(), "count": count}
            for bucket, count in counts_by_hour.items()
        ]

        last_event = session.scalar(
            select(SecurityEvent)
            .where(tenant_filter)
            .order_by(SecurityEvent.occurred_at.desc())
            .limit(1)
        )
        alert_events = session.scalars(
            select(SecurityEvent)
            .where(alert_filter)
            .order_by(SecurityEvent.occurred_at.desc())
            .limit(10)
        ).all()

        return {
            "tenant_id": settings.tenant_id,
            "source_state": "connected" if settings.eve_log_path.is_file() else "waiting",
            "last_event_at": _as_utc(last_event.occurred_at) if last_event else None,
            "total_events": total_events,
            "alert_count": alert_count,
            "demo_alert_count": demo_alert_count,
            "critical_count": critical_count,
            "unique_assets": unique_assets,
            "severity_counts": severity_counts,
            "event_activity": event_activity,
            "alerts": [_event_payload(event) for event in alert_events],
        }

    @app.get("/api/events")
    def events(
        limit: int = Query(default=100, ge=1, le=500),
        session: Session = Depends(get_session),
        _: UserAccount = Depends(require_roles("administrator", "analyst")),
    ) -> dict[str, Any]:
        rows = session.scalars(
            select(SecurityEvent)
            .where(SecurityEvent.tenant_id == settings.tenant_id)
            .order_by(SecurityEvent.occurred_at.desc())
            .limit(limit)
        ).all()
        return {"tenant_id": settings.tenant_id, "items": [_event_payload(row) for row in rows]}

    @app.get("/api/events/{event_id}")
    def event_detail(
        event_id: int,
        session: Session = Depends(get_session),
        _: UserAccount = Depends(require_roles("administrator", "analyst")),
    ) -> dict[str, Any]:
        event = session.scalar(
            select(SecurityEvent).where(
                SecurityEvent.id == event_id,
                SecurityEvent.tenant_id == settings.tenant_id,
            )
        )
        if event is None:
            raise HTTPException(status_code=404, detail="event not found")
        return _event_payload(event, include_raw=True)

    return app


def create_default_app() -> FastAPI:
    settings = Settings.from_env()
    engine = build_engine(settings.database_url)
    return create_app(
        settings=settings,
        session_factory=build_session_factory(engine),
    )
