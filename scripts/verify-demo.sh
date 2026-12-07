#!/usr/bin/env bash
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$REPO_ROOT"

API_URL="http://127.0.0.1:${API_PORT:-8000}"
DASHBOARD_URL="http://127.0.0.1:${WEB_PORT:-3000}"

health="$(curl --fail --silent --show-error --max-time 5 "$API_URL/healthz")"
[[ "$health" == *'"status":"ok"'* ]] || {
  echo "FAIL: FastAPI health response: $health" >&2
  exit 1
}
echo "PASS: FastAPI and PostgreSQL health"

dashboard="$(curl --fail --silent --show-error --max-time 10 "$API_URL/api/dashboard")"
events="$(curl --fail --silent --show-error --max-time 10 "$API_URL/api/events?limit=100")"
python3 -c 'import json,sys; d=json.load(sys.stdin); assert d["total_events"] >= 1; assert d["alert_count"] >= 1; assert d["severity_counts"]["medium"] >= 1; assert any(a["signature"] == "NETWORK-SENTINEL TEST TCP connection to port 8080" and a["is_demo"] for a in d["alerts"])' <<<"$dashboard"
python3 -c 'import json,sys; d=json.load(sys.stdin); assert any(e["event_type"] == "alert" and e["is_demo"] for e in d["items"]); assert any(e["event_type"] == "flow" for e in d["items"])' <<<"$events"
echo "PASS: API returns stored events and the controlled Suricata test detection"

db_events="$(docker compose exec -T postgres psql \
  -U "${POSTGRES_USER:-sentinel}" \
  -d "${POSTGRES_DB:-network_sentinel}" \
  -Atc "SELECT COUNT(*) FROM security_events")"
[[ "$db_events" =~ ^[0-9]+$ ]] && (( db_events >= 1 ))
echo "PASS: PostgreSQL contains $db_events persisted event rows"

page="$(curl --fail --silent --show-error --max-time 10 "$DASHBOARD_URL/")"
[[ "$page" == *"API CONNECTED"* ]]
[[ "$page" == *"Events processed"* ]]
[[ "$page" == *"NETWORK-SENTINEL TEST TCP connection to port 8080"* ]]
[[ "$page" == *"DEMO"* ]]
echo "PASS: overview renders live metrics and marks controlled demo telemetry"

for route in alerts events assets sensors investigations; do
  page="$(curl --fail --silent --show-error --max-time 10 "$DASHBOARD_URL/$route")"
  [[ "$page" == *"API CONNECTED"* ]] || {
    echo "FAIL: $route page did not render with backend connectivity" >&2
    exit 1
  }
done
alert_id="$(python3 -c 'import json,sys; d=json.load(sys.stdin); print(next(x["id"] for x in d["items"] if x["event_type"] == "alert"))' <<<"$events")"
alert_detail="$(curl --fail --silent --show-error --max-time 10 "$DASHBOARD_URL/alerts/$alert_id")"
[[ "$alert_detail" == *"Inspect raw Suricata EVE JSON"* ]]
[[ "$alert_detail" == *"Signature ID"* ]]
event_id="$(python3 -c 'import json,sys; d=json.load(sys.stdin); print(next(x["id"] for x in d["items"] if x["event_type"] == "flow"))' <<<"$events")"
event_detail="$(curl --fail --silent --show-error --max-time 10 "$DASHBOARD_URL/events/$event_id")"
[[ "$event_detail" == *"Record ID"* || "$event_detail" == *"Flow ID"* ]]
echo "PASS: all sections and metadata/raw-event detail routes render"

if [[ -n "${EVE_OUTPUT_DIR:-}" && -s "$EVE_OUTPUT_DIR/eve.json" ]]; then
  API_EVENTS_JSON="$events" python3 - "$EVE_OUTPUT_DIR/eve.json" <<'PY'
import json
import os
import sys
from datetime import datetime, timezone

eve_path = sys.argv[1]
api_events = json.loads(os.environ["API_EVENTS_JSON"])["items"]

with open(eve_path, encoding="utf-8") as event_file:
    expected = next(
        event
        for line in event_file
        if (event := json.loads(line)).get("event_type") == "alert"
    )

expected_at = datetime.fromisoformat(expected["timestamp"].replace("Z", "+00:00"))
expected_at = expected_at.astimezone(timezone.utc)
matched = any(
    item.get("is_demo")
    and item.get("metadata", {}).get("alert", {}).get("signature_id") == 1000001
    and datetime.fromisoformat(item["timestamp"].replace("Z", "+00:00")).astimezone(timezone.utc) == expected_at
    for item in api_events
)
assert matched, "this run's EVE alert was not persisted and returned by the API"
PY
  echo "PASS: this run's EVE alert is present in the tenant API data"
fi
