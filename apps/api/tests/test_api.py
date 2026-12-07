import asyncio
import unittest
from datetime import datetime, timezone
from pathlib import Path
import tempfile

import httpx
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.config import Settings
from app.database import Base
from app.main import create_app
from app.models import SecurityEvent


class DashboardApiTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.engine = create_engine(f"sqlite:///{Path(self.directory.name) / 'api.db'}")
        Base.metadata.create_all(self.engine)
        self.session_factory = sessionmaker(bind=self.engine, expire_on_commit=False)
        with self.session_factory.begin() as session:
            session.add_all(
                [
                    SecurityEvent(
                        tenant_id="local-demo",
                        event_key="demo-alert",
                        occurred_at=datetime(2026, 12, 4, 6, 30, tzinfo=timezone.utc),
                        event_type="alert",
                        src_ip="192.0.2.10",
                        dest_ip="198.51.100.20",
                        protocol="TCP",
                        alert_signature="Test alert",
                        alert_severity=1,
                        raw_event={"event_type": "alert"},
                    ),
                    SecurityEvent(
                        tenant_id="local-demo",
                        event_key="demo-flow",
                        occurred_at=datetime(2026, 12, 4, 6, 31, tzinfo=timezone.utc),
                        event_type="flow",
                        src_ip="192.0.2.10",
                        dest_ip="198.51.100.20",
                        protocol="TCP",
                        raw_event={"event_type": "flow"},
                    ),
                    SecurityEvent(
                        tenant_id="tenant-b",
                        event_key="other-tenant-alert",
                        occurred_at=datetime(2026, 12, 4, 6, 32, tzinfo=timezone.utc),
                        event_type="alert",
                        alert_signature="Other tenant alert",
                        alert_severity=1,
                        raw_event={"event_type": "alert"},
                    ),
                ]
            )
        settings = Settings(
            database_url="sqlite://",
            tenant_id="local-demo",
            eve_log_path=Path(self.directory.name) / "missing-eve.json",
            ingest_interval=1,
        )
        self.app = create_app(
            settings=settings,
            session_factory=self.session_factory,
            initialize_schema=False,
            start_ingestor=False,
        )

    def tearDown(self):
        self.engine.dispose()
        self.directory.cleanup()

    def _get(self, path: str) -> httpx.Response:
        async def send_request() -> httpx.Response:
            async with httpx.AsyncClient(
                transport=httpx.ASGITransport(app=self.app),
                base_url="http://test",
            ) as client:
                return await client.get(path)

        return asyncio.run(send_request())

    def test_dashboard_returns_live_tenant_scoped_telemetry(self):
        response = self._get("/api/dashboard")

        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(body["tenant_id"], "local-demo")
        self.assertEqual(body["total_events"], 2)
        self.assertEqual(body["alert_count"], 1)
        self.assertEqual(body["critical_count"], 1)
        self.assertEqual(body["unique_assets"], 2)
        self.assertEqual(body["alerts"][0]["signature"], "Test alert")
        self.assertNotIn("Other tenant alert", str(body))

    def test_events_endpoint_caps_results_and_returns_normalized_fields(self):
        response = self._get("/api/events?limit=1")

        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(len(body["items"]), 1)
        self.assertEqual(body["items"][0]["event_type"], "flow")


if __name__ == "__main__":
    unittest.main()
