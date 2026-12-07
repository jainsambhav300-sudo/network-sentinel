#!/usr/bin/env bash
set -euo pipefail
REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$REPO_ROOT"
command -v docker >/dev/null || { echo "Docker is required." >&2; exit 1; }
docker compose version >/dev/null || { echo "Docker Compose is required." >&2; exit 1; }
DEMO_RUN_ID="$(date -u +%Y%m%dT%H%M%S%N)"
export DEMO_RUN_ID
export EVE_OUTPUT_DIR="$REPO_ROOT/data/demo-runs/$DEMO_RUN_ID"
mkdir -m 0777 -p "$EVE_OUTPUT_DIR"
echo "Suricata output: $EVE_OUTPUT_DIR"
echo "Starting the local demo on http://localhost:${WEB_PORT:-3000}"
docker compose up --build --detach
