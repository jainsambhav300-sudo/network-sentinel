#!/usr/bin/env bash
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$REPO_ROOT"

API_URL="http://127.0.0.1:${API_PORT:-8000}"
DASHBOARD_URL="http://127.0.0.1:${WEB_PORT:-3000}"

health="$(curl --fail --silent --show-error --max-time 5 "$API_URL/healthz")"
[[ "$health" == *'"status":"ok"'* ]] || { echo "FAIL: FastAPI health response: $health" >&2; exit 1; }
echo "PASS: FastAPI health"

dashboard="$(curl --fail --silent --show-error --max-time 10 "$API_URL/api/dashboard")"
python3 -c 'import json,sys; d=json.load(sys.stdin); assert d["total_events"] >= 1; assert d["alert_count"] >= 1; assert d["severity_counts"]["medium"] >= 1; assert any(a["signature"] == "NETWORK-SENTINEL TEST TCP connection to port 8080" for a in d["alerts"])' <<<"$dashboard"
echo "PASS: dashboard API returns persisted events and the Suricata alert"

events="$(curl --fail --silent --show-error --max-time 10 "$API_URL/api/events?limit=100")"
python3 -c 'import json,sys; d=json.load(sys.stdin); assert any(e["event_type"] == "alert" for e in d["items"]); assert any(e["event_type"] == "flow" for e in d["items"])' <<<"$events"
echo "PASS: events API returns alert and flow records"

db_events="$(docker compose exec -T postgres psql -U "${POSTGRES_USER:-sentinel}" -d "${POSTGRES_DB:-network_sentinel}" -Atc "SELECT COUNT(*) FROM security_events")"
[[ "$db_events" =~ ^[0-9]+$ ]] && (( db_events >= 1 ))
echo "PASS: PostgreSQL contains ${db_events} event rows"

page="$(curl --fail --silent --show-error --max-time 10 "$DASHBOARD_URL/")"
[[ "$page" == *"API CONNECTED"* ]]
[[ "$page" == *"Events processed"* ]]
[[ "$page" == *"NETWORK-SENTINEL TEST TCP connection to port 8080"* ]]
echo "PASS: rendered Next.js dashboard shows live metrics and the Suricata detection"

for route in alerts events assets sensors investigations; do
  page="$(curl --fail --silent --show-error --max-time 10 "$DASHBOARD_URL/$route")"
  [[ "$page" == *"API CONNECTED"* ]] || { echo "FAIL: $route page did not render with backend connectivity" >&2; exit 1; }
done
alert_id="$(python3 -c 'import json,sys; d=json.load(sys.stdin); print(next(x["id"] for x in d["items"] if x["event_type"] == "alert"))' <<<"$events")"
alert_detail="$(curl --fail --silent --show-error --max-time 10 "$DASHBOARD_URL/alerts/$alert_id")"
[[ "$alert_detail" == *"NETWORK-SENTINEL TEST TCP connection to port 8080"* ]]
event_id="$(python3 -c 'import json,sys; d=json.load(sys.stdin); print(next(x["id"] for x in d["items"] if x["event_type"] == "flow"))' <<<"$events")"
event_detail="$(curl --fail --silent --show-error --max-time 10 "$DASHBOARD_URL/events/$event_id")"
[[ "$event_detail" == *"Record ID"* ]]
echo "PASS: all section routes and API-backed alert/event detail pages render"
