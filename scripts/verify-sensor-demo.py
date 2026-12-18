#!/usr/bin/env python3
"""CI-only authenticated sensor smoke using synthetic telemetry and localhost."""

import json
import os
import sys
from datetime import datetime, timezone
from urllib.error import HTTPError
from urllib.request import Request, urlopen


def post(url: str, event: dict, key: str) -> tuple[int, dict]:
    request = Request(url, data=json.dumps(event).encode(), method="POST",
                      headers={"Content-Type": "application/json", "X-Sensor-Key": key})
    try:
        with urlopen(request, timeout=10) as response:
            return response.status, json.load(response)
    except HTTPError as error:
        return error.code, {}


def main() -> int:
    # stdout from disposable sensor provisioner is piped here, never logged.
    fields = dict(line.strip().split("=", 1) for line in sys.stdin if "=" in line)
    if fields.get("sensor_id") != "ci-demo-sensor" or not fields.get("sensor_key"):
        raise SystemExit("FAIL: disposable sensor credentials not received")
    url = f"http://127.0.0.1:{int(os.getenv('WEB_PORT', '3000'))}/api/ingest/sensors/ci-demo-sensor/events"
    event = {
        "event_type": "alert", "timestamp": datetime.now(timezone.utc).isoformat(),
        "src_ip": "192.0.2.10", "dest_ip": "198.51.100.20",
        "alert": {"signature": "NETWORK-SENTINEL synthetic sensor smoke", "severity": 3, "signature_id": 1000001},
        "tenant_id": "must-not-override-sensor-tenant",
    }
    bad_status, _ = post(url, event, "invalid-ci-key")
    if bad_status != 401:
        raise SystemExit("FAIL: proxy did not reject invalid sensor credentials")
    large_status, _ = post(url, {**event, "padding": "x" * 1_048_576}, fields["sensor_key"])
    if large_status != 413:
        raise SystemExit("FAIL: sensor gateway did not enforce its payload size limit")
    first_status, first = post(url, event, fields["sensor_key"])
    if first_status != 200 or first.get("accepted") != 1 or first.get("duplicates") != 0:
        raise SystemExit("FAIL: proxy did not accept one synthetic sensor event")
    second_status, second = post(url, event, fields["sensor_key"])
    if second_status != 200 or second.get("accepted") != 0 or second.get("duplicates") != 1:
        raise SystemExit("FAIL: duplicate sensor delivery was not idempotent")
    print("PASS: web sensor proxy authenticates and persists once across duplicate deliveries")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
