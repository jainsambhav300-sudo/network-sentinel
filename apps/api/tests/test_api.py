import asyncio
import hashlib
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
import tempfile

import httpx
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.config import Settings
from app.database import Base
from app.main import create_app
from app.models import AuthSession, SecurityEvent, UserAccount


class DashboardApiTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.engine = create_engine(f"sqlite:///{Path(self.directory.name) / 'api.db'}")
        Base.metadata.create_all(self.engine)
        self.session_factory = sessionmaker(bind=self.engine, expire_on_commit=False)
        self.alert_raw = {
            "event_type": "alert",
            "flow_id": 123456,
            "direction": "to_server",
            "pkt_src": "wire/pcap",
            "alert": {
                "action": "allowed",
                "gid": 1,
                "signature_id": 1000001,
                "rev": 1,
                "signature": "NETWORK-SENTINEL TEST TCP connection to port 8080",
                "category": "",
                "severity": 3,
            },
        }
        with self.session_factory.begin() as session:
            session.add_all(
                [
                    SecurityEvent(
                        tenant_id="local-demo",
                        event_key="demo-alert",
                        occurred_at=datetime(2026, 12, 4, 6, 30, tzinfo=timezone.utc),
                        event_type="alert",
                        src_ip="192.0.2.10",
                        src_port=45678,
                        dest_ip="198.51.100.20",
                        dest_port=8080,
                        protocol="TCP",
                        alert_signature="NETWORK-SENTINEL TEST TCP connection to port 8080",
                        alert_severity=3,
                        raw_event=self.alert_raw,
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
        token = "existing-api-test-session"
        with self.session_factory.begin() as session:
            user = UserAccount(
                username="analyst@example.test",
                password_hash="test-only-unused-hash",
                role="analyst",
                is_active=True,
            )
            session.add(user)
            session.flush()
            session.add(
                AuthSession(
                    token_hash=hashlib.sha256(token.encode()).hexdigest(),
                    user_id=user.id,
                    expires_at=datetime.now(timezone.utc) + timedelta(hours=1),
                )
            )
        self.auth_cookie = f"ns_session={token}"
        settings = Settings(
            database_url="sqlite://",
            tenant_id="local-demo",
            eve_log_path=Path(self.directory.name) / "missing-eve.json",
            ingest_interval=1,
        )
        self.app = create_app(
            settings=settings,
            session_factory=self.session_factory,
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
                return await client.get(path, headers={"cookie": self.auth_cookie})

        return asyncio.run(send_request())

    def test_dashboard_returns_live_tenant_scoped_telemetry(self):
        response = self._get("/api/dashboard")

        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(body["tenant_id"], "local-demo")
        self.assertEqual(body["total_events"], 2)
        self.assertEqual(body["alert_count"], 1)
        self.assertEqual(body["demo_alert_count"], 1)
        self.assertEqual(body["critical_count"], 0)
        self.assertEqual(body["severity_counts"]["medium"], 1)
        self.assertEqual(body["unique_assets"], 2)
        self.assertEqual(body["alerts"][0]["signature"], "NETWORK-SENTINEL TEST TCP connection to port 8080")
        self.assertNotIn("Other tenant alert", str(body))

    def test_events_endpoint_caps_results_and_returns_normalized_fields(self):
        response = self._get("/api/events?limit=1")

        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(len(body["items"]), 1)
        self.assertEqual(body["items"][0]["event_type"], "flow")

    def test_event_detail_returns_raw_suricata_metadata_and_demo_classification(self):
        response = self._get("/api/events/1")

        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(body["raw_event"], self.alert_raw)
        self.assertEqual(body["metadata"]["flow_id"], 123456)
        self.assertEqual(body["metadata"]["direction"], "to_server")
        self.assertEqual(body["metadata"]["alert"]["signature_id"], 1000001)
        self.assertTrue(body["is_demo"])

    def test_event_detail_does_not_expose_another_tenant(self):
        response = self._get("/api/events/3")

        self.assertEqual(response.status_code, 404)


if __name__ == "__main__":
    unittest.main()
