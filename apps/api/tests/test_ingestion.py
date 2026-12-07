import json
import tempfile
import unittest
from pathlib import Path

from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker

from app.database import Base
from app.ingestion import ingest_eve_file
from app.models import SecurityEvent


def eve_line(timestamp: str, event_type: str = "alert") -> dict:
    event = {"timestamp": timestamp, "event_type": event_type, "src_ip": "192.0.2.10"}
    if event_type == "alert":
        event["alert"] = {"severity": 1, "signature": "Test alert"}
    return event


class EveFileIngestionTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.path = Path(self.directory.name) / "eve.json"
        self.engine = create_engine(f"sqlite:///{Path(self.directory.name) / 'events.db'}")
        Base.metadata.create_all(self.engine)
        self.session_factory = sessionmaker(bind=self.engine)

    def tearDown(self):
        self.engine.dispose()
        self.directory.cleanup()

    def test_ingests_complete_lines_once_and_keeps_tenant_scope(self):
        first = json.dumps(eve_line("2026-12-04T06:30:00Z"))
        second = json.dumps(eve_line("2026-12-04T06:31:00Z", "flow"))
        self.path.write_text(first + "\nnot-json\n" + second + "\n", encoding="utf-8")

        inserted = ingest_eve_file(self.session_factory, tenant_id="local-demo", path=self.path)
        repeated = ingest_eve_file(self.session_factory, tenant_id="local-demo", path=self.path)
        separate_run = ingest_eve_file(
            self.session_factory,
            tenant_id="local-demo",
            path=self.path,
            source_id="run-two",
        )
        other_tenant = ingest_eve_file(self.session_factory, tenant_id="tenant-b", path=self.path)

        with self.session_factory() as session:
            events = session.scalars(select(SecurityEvent).order_by(SecurityEvent.tenant_id)).all()

        self.assertEqual(inserted, 2)
        self.assertEqual(repeated, 0)
        self.assertEqual(separate_run, 2)
        self.assertEqual(other_tenant, 2)
        self.assertEqual(len(events), 6)
        self.assertEqual([event.tenant_id for event in events].count("local-demo"), 4)

    def test_keeps_separate_replays_but_does_not_duplicate_a_reread(self):
        first = json.dumps(eve_line("2026-12-04T06:30:00Z"))
        second = json.dumps(eve_line("2026-12-04T06:31:00Z"))
        self.path.write_text(first + "\n" + second + "\n", encoding="utf-8")

        initial = ingest_eve_file(
            self.session_factory,
            tenant_id="local-demo",
            path=self.path,
            source_id="demo-run",
        )
        reread = ingest_eve_file(
            self.session_factory,
            tenant_id="local-demo",
            path=self.path,
            source_id="demo-run",
        )

        with self.session_factory() as session:
            events = session.scalars(
                select(SecurityEvent).order_by(SecurityEvent.occurred_at)
            ).all()

        self.assertEqual(initial, 2)
        self.assertEqual(reread, 0)
        self.assertEqual(len(events), 2)
        self.assertNotEqual(events[0].event_key, events[1].event_key)
        self.assertNotEqual(events[0].occurred_at, events[1].occurred_at)

    def test_waits_for_a_partial_line_before_advancing_the_cursor(self):
        complete = json.dumps(eve_line("2026-12-04T06:30:00Z"))
        partial = json.dumps(eve_line("2026-12-04T06:31:00Z"))
        self.path.write_text(complete + "\n" + partial[:20], encoding="utf-8")

        first_pass = ingest_eve_file(self.session_factory, tenant_id="local-demo", path=self.path)
        with self.path.open("a", encoding="utf-8") as event_file:
            event_file.write(partial[20:] + "\n")
        second_pass = ingest_eve_file(self.session_factory, tenant_id="local-demo", path=self.path)

        with self.session_factory() as session:
            count = len(session.scalars(select(SecurityEvent)).all())

        self.assertEqual(first_pass, 1)
        self.assertEqual(second_pass, 1)
        self.assertEqual(count, 2)


if __name__ == "__main__":
    unittest.main()
