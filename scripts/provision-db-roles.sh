#!/usr/bin/env bash
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$REPO_ROOT"
if [[ ! -f .env ]]; then
  echo "Missing .env. Copy .env.example and set unique credentials first." >&2
  exit 1
fi
set -a
. ./.env
set +a
mode="$(stat -c %a .env)"
if [[ "$mode" != "600" && "$mode" != "400" ]]; then
  echo "Restrict .env permissions to owner read/write before provisioning." >&2
  exit 1
fi

: "${POSTGRES_USER:?POSTGRES_USER is required}"
: "${POSTGRES_PASSWORD:?POSTGRES_PASSWORD is required}"
: "${POSTGRES_DB:?POSTGRES_DB is required}"
if [[ "$POSTGRES_USER" != "sentinel" || "$POSTGRES_DB" != "network_sentinel" ]]; then
  echo "Provisioning is scoped to the existing sentinel/network_sentinel database." >&2
  exit 1
fi
if [[ "$POSTGRES_PASSWORD" == REPLACE_* ]]; then
  echo "Replace the bootstrap credential placeholder before provisioning." >&2
  exit 1
fi
: "${DATABASE_URL:?DATABASE_URL runtime URL is required}"
: "${MIGRATION_DATABASE_URL:?MIGRATION_DATABASE_URL is required}"

export NS_ADMIN_PASSWORD="$POSTGRES_PASSWORD"
export NS_RUNTIME_PASSWORD="$(NS_URL="$DATABASE_URL" python3 -c 'import os; from urllib.parse import urlsplit, unquote; print(unquote(urlsplit(os.environ["NS_URL"]).password or ""))')"
export NS_MIGRATION_PASSWORD="$(NS_URL="$MIGRATION_DATABASE_URL" python3 -c 'import os; from urllib.parse import urlsplit, unquote; print(unquote(urlsplit(os.environ["NS_URL"]).password or ""))')"

runtime_user="$(NS_URL="$DATABASE_URL" python3 -c 'import os; from urllib.parse import urlsplit, unquote; print(unquote(urlsplit(os.environ["NS_URL"]).username or ""))')"
migration_user="$(NS_URL="$MIGRATION_DATABASE_URL" python3 -c 'import os; from urllib.parse import urlsplit, unquote; print(unquote(urlsplit(os.environ["NS_URL"]).username or ""))')"
if [[ "$runtime_user" != "network_sentinel_runtime" || "$migration_user" != "network_sentinel_migrator" ]]; then
  echo "Database URLs must use the configured runtime and migration roles." >&2
  exit 1
fi
if [[ "$NS_RUNTIME_PASSWORD" == REPLACE_* || "$NS_MIGRATION_PASSWORD" == REPLACE_* ]]; then
  echo "Replace all database credential placeholders before provisioning." >&2
  exit 1
fi
if [[ -z "$NS_ADMIN_PASSWORD" || -z "$NS_RUNTIME_PASSWORD" || -z "$NS_MIGRATION_PASSWORD" ]]; then
  echo "Database role passwords must not be empty." >&2
  exit 1
fi

role_count="$(docker compose exec -T postgres psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -At -v ON_ERROR_STOP=1 -c "SELECT count(*) FROM pg_roles WHERE rolname IN ('network_sentinel_runtime','network_sentinel_migrator')")"
if [[ "$role_count" != "0" ]]; then
  echo "Pilot database roles already exist; refusing to re-provision them." >&2
  exit 1
fi

docker compose exec -T \
  -e NS_ADMIN_PASSWORD \
  -e NS_RUNTIME_PASSWORD \
  -e NS_MIGRATION_PASSWORD \
  postgres psql -q -U "$POSTGRES_USER" -d "$POSTGRES_DB" -v ON_ERROR_STOP=1 \
  < scripts/provision-db-roles.sql

echo "Database roles provisioned; credentials were not displayed."
