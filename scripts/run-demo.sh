#!/usr/bin/env bash
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$REPO_ROOT"

command -v docker >/dev/null || { echo "Docker is required." >&2; exit 1; }
docker compose version >/dev/null || {
  echo "Docker Compose is required." >&2
  exit 1
}

DEMO_RUN_ID="$(date -u +%Y%m%dT%H%M%S%N)"
export DEMO_RUN_ID
export EVE_OUTPUT_DIR="$REPO_ROOT/data/demo-runs/$DEMO_RUN_ID"
mkdir -m 0777 -p "$EVE_OUTPUT_DIR"

echo "Starting local Network Sentinel demo."
echo "Suricata EVE output: $EVE_OUTPUT_DIR"
echo "Compose ports are bound to loopback only."

docker compose up --build --detach

ready=0
for attempt in $(seq 1 60); do
  if docker compose exec -T postgres pg_isready \
    -U "${POSTGRES_USER:-sentinel}" \
    -d "${POSTGRES_DB:-network_sentinel}" >/dev/null 2>&1 \
    && curl --fail --silent --max-time 2 \
      "http://127.0.0.1:${API_PORT:-8000}/healthz" >/dev/null \
    && curl --fail --silent --max-time 3 \
      "http://127.0.0.1:${WEB_PORT:-3000}/login" >/dev/null; then
    ready=1
    break
  fi
  sleep 1
done

if [[ "$ready" -ne 1 ]]; then
  echo "PostgreSQL, FastAPI, or the dashboard did not become ready." >&2
  docker compose ps
  exit 1
fi

./scripts/verify-demo.sh

echo
echo "Demo is ready:"
echo "  Dashboard: http://127.0.0.1:${WEB_PORT:-3000}"
echo "  API health: http://127.0.0.1:${API_PORT:-8000}/healthz"
echo "  API dashboard: http://127.0.0.1:${API_PORT:-8000}/api/dashboard"
echo
docker compose ps
