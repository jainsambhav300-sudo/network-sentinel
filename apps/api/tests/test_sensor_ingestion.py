import asyncio
import hashlib
import json
import tempfile
import unittest
from pathlib import Path

import httpx
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker

from app.config import Settings
from app.database import Base
from app.main import create_app
from app.models import SecurityEvent, Sensor
from app.sensor_ingestion import RATE_LIMIT_REQUESTS, SensorRateLimiter


class SensorIngestionApiTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.engine = create_engine(f"sqlite:///{Path(self.directory.name) / 'sensor.db'}")
        Base.metadata.create_all(self.engine)
        self.sessions = sessionmaker(bind=self.engine, expire_on_commit=False)
        self.sensor_key = "sensor-test-key-with-enough-entropy"
        with self.sessions.begin() as session:
            session.add(
                Sensor(
                    sensor_id="sensor-a",
                    tenant_id="tenant-a",
                    credential_hash=hashlib.sha256(self.sensor_key.encode()).hexdigest(),
                    is_active=True,
                )
            )
            session.add(
                Sensor(
                    sensor_id="sensor-b",
                    tenant_id="tenant-b",
                    credential_hash=hashlib.sha256(b"sensor-b-key").hexdigest(),
                    is_active=True,
                )
            )
        self.settings = Settings(
            database_url="sqlite://",
            tenant_id="local-demo",
            eve_log_path=Path(self.directory.name) / "missing-eve.json",
            ingest_interval=1,
        )
        self.app = create_app(
            settings=self.settings,
            session_factory=self.sessions,
            start_ingestor=False,
        )

    def tearDown(self):
        self.engine.dispose()
        self.directory.cleanup()

    def request(self, payload, *, sensor_id="sensor-a", sensor_key=None, headers=None):
        request_headers = {"content-type": "application/json"}
        if sensor_key is not None:
            request_headers["x-sensor-key"] = sensor_key
        if headers:
            request_headers.update(headers)

        async def send():
            async with httpx.AsyncClient(
                transport=httpx.ASGITransport(app=self.app),
                base_url="http://test",
            ) as client:
                return await client.post(
                    f"/api/ingest/sensors/{sensor_id}/events",
                    content=json.dumps(payload),
                    headers=request_headers,
                )

        return asyncio.run(send())

    def event(self, *, timestamp="2026-12-08T05:00:00Z", signature="test signature"):
        return {
            "timestamp": timestamp,
            "event_type": "alert",
            "src_ip": "192.0.2.10",
            "src_port": 12345,
            "dest_ip": "198.51.100.20",
            "dest_port": 443,
            "proto": "TCP",
            "alert": {"signature": signature, "severity": 2, "signature_id": 42},
        }

    def test_valid_sensor_authentication_persists_tenant_scoped_event(self):
        response = self.request(self.event(), sensor_key=self.sensor_key)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["accepted"], 1)
        with self.sessions() as session:
            stored = session.scalars(select(SecurityEvent)).all()
            self.assertEqual(len(stored), 1)
            self.assertEqual(stored[0].tenant_id, "tenant-a")
            self.assertEqual(stored[0].raw_event["alert"]["signature_id"], 42)

    def test_sensor_credential_is_stored_as_a_hash(self):
        with self.sessions() as session:
            sensor = session.get(Sensor, "sensor-a")
            self.assertEqual(len(sensor.credential_hash), 64)
            self.assertNotEqual(sensor.credential_hash, self.sensor_key)

    def test_sensor_rate_limiter_rejects_requests_after_window_limit(self):
        limiter = SensorRateLimiter()

        for index in range(RATE_LIMIT_REQUESTS):
            self.assertTrue(limiter.allowed("sensor-a:client", 1.0))
        self.assertFalse(limiter.allowed("sensor-a:client", 1.0))

    def test_invalid_sensor_authentication_is_denied(self):
        response = self.request(self.event(), sensor_key="wrong-key")

        self.assertEqual(response.status_code, 401)

    def test_invalid_event_payload_is_rejected_without_partial_persistence(self):
        response = self.request([self.event(), {"event_type": "alert"}], sensor_key=self.sensor_key)

        self.assertEqual(response.status_code, 422)
        with self.sessions() as session:
            self.assertEqual(session.scalar(select(SecurityEvent.id)), None)

    def test_oversized_payload_is_rejected(self):
        response = self.request(self.event(signature="x" * 2_000_000), sensor_key=self.sensor_key)

        self.assertEqual(response.status_code, 413)

    def test_chunked_payload_is_rejected_without_draining_entire_stream(self):
        async def chunks():
            yield b"x" * 600_000
            yield b"x" * 600_000
            self.fail("over-limit stream was read beyond the size ceiling")

        async def send():
            async with httpx.AsyncClient(
                transport=httpx.ASGITransport(app=self.app),
                base_url="http://test",
            ) as client:
                return await client.post(
                    "/api/ingest/sensors/sensor-a/events",
                    content=chunks(),
                    headers={"x-sensor-key": self.sensor_key},
                )

        self.assertEqual(asyncio.run(send()).status_code, 413)

    def test_duplicate_delivery_is_idempotent(self):
        first = self.request(self.event(), sensor_key=self.sensor_key)
        second = self.request(self.event(), sensor_key=self.sensor_key)

        self.assertEqual(first.status_code, 200)
        self.assertEqual(second.status_code, 200)
        self.assertEqual(second.json()["duplicates"], 1)
        with self.sessions() as session:
            self.assertEqual(len(session.scalars(select(SecurityEvent)).all()), 1)

    def test_sensor_identity_controls_tenant_and_cannot_be_changed_by_payload(self):
        payload = self.event()
        payload["tenant_id"] = "tenant-b"
        response = self.request(payload, sensor_key=self.sensor_key)

        self.assertEqual(response.status_code, 200)
        with self.sessions() as session:
            stored = session.scalar(select(SecurityEvent))
            self.assertEqual(stored.tenant_id, "tenant-a")

    def test_inactive_sensor_is_denied(self):
        with self.sessions.begin() as session:
            sensor = session.get(Sensor, "sensor-a")
            sensor.is_active = False

        response = self.request(self.event(), sensor_key=self.sensor_key)

        self.assertEqual(response.status_code, 401)

    def test_missing_sensor_key_is_denied(self):
        response = self.request(self.event())

        self.assertEqual(response.status_code, 401)


if __name__ == "__main__":
    unittest.main()
