#!/usr/bin/env bash
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$REPO_ROOT"
umask 077
mkdir -p data/backups
chmod 700 data/backups
stamp="$(date -u +%Y%m%dT%H%M%SZ)"
backup="data/backups/network-sentinel-${stamp}.dump"

docker compose exec -T postgres sh -c 'pg_dump -U "$POSTGRES_USER" -d "$POSTGRES_DB" -Fc' > "$backup"
chmod 600 "$backup"
test -s "$backup"
cat "$backup" | docker compose exec -T postgres pg_restore --list > /dev/null
cat "$backup" | docker compose exec -T postgres pg_restore --exit-on-error --file=/dev/null

echo "Backup created and archive integrity checked: $backup"
