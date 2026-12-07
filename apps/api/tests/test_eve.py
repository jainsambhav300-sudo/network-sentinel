import unittest

from app.eve import normalize_event


class NormalizeEventTests(unittest.TestCase):
    def test_normalizes_alert_event_and_keeps_raw_payload(self):
        raw = {
            "timestamp": "2026-12-04T06:30:00.000000+0000",
            "event_type": "alert",
            "src_ip": "192.0.2.10",
            "src_port": 45678,
            "dest_ip": "198.51.100.20",
            "dest_port": 8080,
            "proto": "TCP",
            "alert": {"severity": 1, "signature": "Test alert"},
        }

        event = normalize_event(raw, tenant_id="local-demo", source_ref="eve:0")

        self.assertEqual(event["tenant_id"], "local-demo")
        self.assertEqual(event["event_type"], "alert")
        self.assertEqual(event["src_ip"], "192.0.2.10")
        self.assertEqual(event["dest_port"], 8080)
        self.assertEqual(event["alert_severity"], 1)
        self.assertEqual(event["alert_signature"], "Test alert")
        self.assertEqual(event["raw_event"], raw)

    def test_rejects_records_without_a_valid_timestamp_or_event_type(self):
        self.assertIsNone(normalize_event({"event_type": "alert"}, tenant_id="local-demo", source_ref="eve:1"))
        self.assertIsNone(
            normalize_event(
                {"timestamp": "not-a-time", "event_type": "alert"},
                tenant_id="local-demo",
                source_ref="eve:2",
            )
        )

    def test_normalizes_non_alert_events(self):
        event = normalize_event(
            {
                "timestamp": "2026-12-04T06:30:00Z",
                "event_type": "flow",
                "src_ip": "192.0.2.10",
                "dest_ip": "198.51.100.20",
                "proto": "TCP",
            },
            tenant_id="local-demo",
            source_ref="eve:3",
        )

        self.assertIsNotNone(event)
        self.assertIsNone(event["alert_severity"])
        self.assertIsNone(event["alert_signature"])


if __name__ == "__main__":
    unittest.main()
