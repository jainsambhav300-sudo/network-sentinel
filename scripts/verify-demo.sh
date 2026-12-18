#!/usr/bin/env bash
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$REPO_ROOT"

API_URL="http://127.0.0.1:${API_PORT:-8000}"
DASHBOARD_URL="http://127.0.0.1:${WEB_PORT:-3000}"

COOKIE_DIR="$(mktemp -d)"
chmod 700 "$COOKIE_DIR"
COOKIE_JAR="$COOKIE_DIR/cookies.txt"
cleanup() {
  if [[ -s "$COOKIE_JAR" ]]; then
    curl --silent --show-error --max-time 5 --cookie "$COOKIE_JAR" \
      --header "Origin: $DASHBOARD_URL" --request POST \
      "$API_URL/api/auth/logout" >/dev/null 2>&1 || true
  fi
  rm -rf "$COOKIE_DIR"
}
trap cleanup EXIT

unauth_status="$(curl --silent --output /dev/null --write-out '%{http_code}' "$API_URL/api/dashboard")"
[[ "$unauth_status" == "401" ]] || {
  echo "FAIL: unauthenticated dashboard API returned HTTP $unauth_status" >&2
  exit 1
}
echo "PASS: unauthenticated dashboard API is denied"

python3 - "$API_URL" "$DASHBOARD_URL" "$COOKIE_JAR" <<'PY'
import getpass
import http.cookiejar
import json
import os
import stat
import sys
import urllib.error
import urllib.request

api_url, web_url, cookie_path = sys.argv[1:]
credentials_path = os.environ.get("NS_VERIFY_CREDENTIALS_FILE")
if credentials_path:
    # CI may supply an ephemeral, owner-only file. Refuse symlinks and
    # group/world-readable credentials, and never print the contents.
    fd = os.open(credentials_path, os.O_RDONLY | os.O_NOFOLLOW)
    with os.fdopen(fd, "r", encoding="utf-8") as credentials:
        metadata = os.fstat(credentials.fileno())
        if (not stat.S_ISREG(metadata.st_mode) or metadata.st_uid != os.getuid()
                or metadata.st_mode & 0o077):
            raise SystemExit("Verification credentials must be an owner-only regular file.")
        username = credentials.readline().strip()
        password = credentials.readline().rstrip("\r\n")
else:
    with open("/dev/tty", "r+", encoding="utf-8", buffering=1) as tty:
        tty.write("Administrator username: ")
        username = tty.readline().strip()
        password = getpass.getpass("Administrator password: ", stream=tty)
jar = http.cookiejar.MozillaCookieJar(cookie_path)
opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))
request = urllib.request.Request(
    api_url + "/api/auth/login",
    data=json.dumps({"username": username, "password": password}).encode("utf-8"),
    headers={"Content-Type": "application/json", "Origin": web_url},
    method="POST",
)
try:
    with opener.open(request, timeout=10) as response:
        if response.status != 200:
            raise SystemExit("Administrator sign-in failed.")
except urllib.error.HTTPError:
    raise SystemExit("Administrator sign-in failed.") from None
jar.save(ignore_discard=True, ignore_expires=True)
os.chmod(cookie_path, 0o600)
print("PASS: authenticated demo session established")
PY

health="$(curl --fail --silent --show-error --max-time 5 "$API_URL/healthz")"
[[ "$health" == *'"status":"ok"'* ]] || {
  echo "FAIL: FastAPI health response: $health" >&2
  exit 1
}
echo "PASS: FastAPI and PostgreSQL health"

dashboard="$(curl --cookie "$COOKIE_JAR" --fail --silent --show-error --max-time 10 "$API_URL/api/dashboard")"
events="$(curl --cookie "$COOKIE_JAR" --fail --silent --show-error --max-time 10 "$API_URL/api/events?limit=100")"
python3 -c 'import json,sys; d=json.load(sys.stdin); assert d["total_events"] >= 1; assert d["alert_count"] >= 1; assert d["severity_counts"]["medium"] >= 1; assert any(a["signature"] == "NETWORK-SENTINEL TEST TCP connection to port 8080" and a["is_demo"] for a in d["alerts"])' <<<"$dashboard"
python3 -c 'import json,sys; d=json.load(sys.stdin); assert any(e["event_type"] == "alert" and e["is_demo"] for e in d["items"]); assert any(e["event_type"] == "flow" for e in d["items"])' <<<"$events"
echo "PASS: API returns stored events and the controlled Suricata test detection"

db_events="$(docker compose exec -T postgres psql \
  -U "${POSTGRES_USER:-sentinel}" \
  -d "${POSTGRES_DB:-network_sentinel}" \
  -Atc "SELECT COUNT(*) FROM security_events")"
[[ "$db_events" =~ ^[0-9]+$ ]] && (( db_events >= 1 ))
echo "PASS: PostgreSQL contains $db_events persisted event rows"

page="$(curl --cookie "$COOKIE_JAR" --fail --silent --show-error --max-time 10 "$DASHBOARD_URL/")"
for expected in "API connected" "Events processed" "NETWORK-SENTINEL TEST TCP connection to port 8080" "DEMO"; do
  [[ "$page" == *"$expected"* ]] || {
    echo "FAIL: overview missing expected rendered marker: $expected" >&2
    exit 1
  }
done
echo "PASS: overview renders live metrics and marks controlled demo telemetry"

for route in alerts events assets sensors investigations; do
  page="$(curl --cookie "$COOKIE_JAR" --fail --silent --show-error --max-time 10 "$DASHBOARD_URL/$route")"
  [[ "$page" == *"API connected"* ]] || {
    echo "FAIL: $route page did not render with backend connectivity" >&2
    exit 1
  }
done
alert_id="$(python3 -c 'import json,sys; d=json.load(sys.stdin); print(next(x["id"] for x in d["items"] if x["event_type"] == "alert"))' <<<"$events")"
alert_detail="$(curl --cookie "$COOKIE_JAR" --fail --silent --show-error --max-time 10 "$DASHBOARD_URL/alerts/$alert_id")"
[[ "$alert_detail" == *"Inspect raw Suricata EVE JSON"* ]]
[[ "$alert_detail" == *"Signature ID"* ]]
event_id="$(python3 -c 'import json,sys; d=json.load(sys.stdin); print(next(x["id"] for x in d["items"] if x["event_type"] == "flow"))' <<<"$events")"
event_detail="$(curl --cookie "$COOKIE_JAR" --fail --silent --show-error --max-time 10 "$DASHBOARD_URL/events/$event_id")"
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
