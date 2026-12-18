#!/usr/bin/env bash
# Fresh local databases only. Existing installations use the upgrade runbook.
set -euo pipefail
REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$REPO_ROOT"
command -v docker >/dev/null || { echo "Docker is required." >&2; exit 1; }
docker compose version >/dev/null
if [[ ! -f .env ]]; then
  python3 scripts/init-demo-env.py
fi

# Verify the effective Compose config (including exported overrides), not
# merely the .env file: never point this fresh-local bootstrap at a cloud DB.
docker compose --profile maintenance config --format json | python3 -c '
import json, sys
from urllib.parse import urlsplit
services = json.load(sys.stdin)["services"]
for service, variable, role in (
    ("api", "DATABASE_URL", "network_sentinel_runtime"),
    ("migrate", "MIGRATION_DATABASE_URL", "network_sentinel_migrator"),
):
    url = urlsplit(services[service]["environment"][variable])
    if (url.scheme not in {"postgres", "postgresql", "postgresql+psycopg"}
            or url.hostname != "postgres" or url.path != "/network_sentinel"
            or url.username != role or url.port not in {None, 5432}):
        raise SystemExit("Fresh local bootstrap requires Compose-local database URLs.")
if services["api"]["environment"]["APP_ENV"] != "development":
    raise SystemExit("Fresh local bootstrap requires APP_ENV=development.")
'
# Use the container's configured local bootstrap identity, not a cloud URL.
docker compose up -d --wait postgres
role_count="$(printf "%s\n" "SELECT count(*) FROM pg_roles WHERE rolname IN ('network_sentinel_runtime','network_sentinel_migrator');" |
  docker compose exec -T postgres sh -ec 'exec psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -At -v ON_ERROR_STOP=1')"
table_count="$(printf "%s\n" "SELECT count(*) FROM pg_tables WHERE schemaname = 'public';" |
  docker compose exec -T postgres sh -ec 'exec psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -At -v ON_ERROR_STOP=1')"
if [[ "$role_count" != "0" || "$table_count" != "0" ]]; then
  echo "Existing database roles or tables detected; no credentials or schema changed." >&2
  echo "For a previously migrated demo run ./scripts/run-demo.sh. For upgrades/resume follow docs/PRODUCTION_RUNBOOK.md." >&2
  exit 1
fi

# Compose creates missing bind-mount paths as root. Pre-create the local
# directories as the invoking user before the one-off API container runs.
mkdir -p data/demo-suricata data/demo-runs
./scripts/provision-db-roles.sh
docker compose run --rm --no-deps --build migrate
docker compose run --rm --no-deps --build -it api python -m app.provision_admin
exec ./scripts/run-demo.sh
