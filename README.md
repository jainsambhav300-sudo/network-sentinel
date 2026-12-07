# Network Sentinel

Network Sentinel is a modular network security information and event management (SIEM) demo. It replays a synthetic packet through Suricata, ingests EVE JSON records into PostgreSQL through FastAPI, and displays tenant-scoped telemetry in Next.js.

## Local demo

Requirements: WSL2 Ubuntu, Docker Desktop with WSL integration, Docker Compose, and internet access for the first image build.

From the repository root in Ubuntu:

```bash
# Optional: create local overrides only if no .env already exists.
if [ ! -f .env ]; then cp .env.example .env; fi
./scripts/run-demo.sh
```

The demo binds only to loopback:

- Dashboard: http://localhost:3000
- API health: http://localhost:8000/healthz
- Dashboard data: http://localhost:8000/api/dashboard
- Recent events: http://localhost:8000/api/events
- Event detail with raw EVE JSON: http://localhost:8000/api/events/{event_id}

The Suricata container generates a one-packet controlled PCAP under `/tmp`, runs local test rule SID 1000001, and writes EVE output to a unique ignored directory under `data/demo-runs/`. The script waits for PostgreSQL and FastAPI, then verifies that the current run's exact EVE alert timestamp is present in the tenant API and dashboard. The API ingests complete JSON lines incrementally and persists them in PostgreSQL.

Every demo run deliberately generates a new test detection. Replayed detections have separate EVE timestamps and flow IDs, so they remain separate records; polling the same EVE line is idempotent. The UI marks SID 1000001 traffic as controlled demo data. These alerts are not customer incidents. No existing event rows are deleted or merged.

Stop with `docker compose down`. The PostgreSQL volume and generated telemetry remain on disk. Removing them is a separate cleanup operation.

## API development and tests

```bash
python3 -m venv apps/api/.venv
apps/api/.venv/bin/pip install -r apps/api/requirements-dev.txt
PYTHONPATH=apps/api apps/api/.venv/bin/python -m unittest discover -s apps/api/tests -v
apps/api/.venv/bin/python -m unittest discover -s tests/fixtures/pcap -p 'test_*.py' -v
```

The web image uses Node 22, which satisfies Next.js. WSL's Node 18 does not.

## Security and scope

The demo uses a fixed tenant ID from `DEMO_TENANT_ID`, scopes all event queries by that tenant, and keeps PostgreSQL private to the Compose network. API and dashboard ports bind to `127.0.0.1`. There is no authentication or authorization layer yet; do not expose or deploy this demo. Production multi-tenant access must derive tenant identity from an authenticated principal before enabling multiple tenants.

See [Project Status](docs/PROJECT_STATUS.md).

## Database credentials and migrations

The API uses `DATABASE_URL` with the `network_sentinel_runtime` role. The separate `MIGRATION_DATABASE_URL` is used only by the one-off migration container; it is never included in the API service environment. The PostgreSQL bootstrap administrator credential is used only by the database service and one-time role provisioning. Keep all three values in the ignored, owner-readable `.env` file or a deployment secret manager. Compose has no credential defaults and the API refuses a missing runtime URL or a URL naming the migration role.

The API does not create or alter tables during startup. For a new database, set unique secrets in `.env`, start PostgreSQL, provision roles, run migrations, then start the application:

```bash
cp .env.example .env
# Replace all credential placeholders with unique URL-safe random values.
chmod 600 .env
docker compose up -d postgres
./scripts/provision-db-roles.sh
docker compose run --rm migrate
docker compose up --build -d
```

For an existing database, create and validate a backup first:

```bash
./scripts/backup-db.sh
```

After verifying the live schema matches the `initial_schema_0001` baseline, mark that schema once without recreating tables, then apply the privilege migration:

```bash
docker compose run --rm migrate alembic stamp initial_schema_0001
docker compose run --rm migrate alembic upgrade head
```

`stamp` records migration history; it does not create or change existing tables. Role provisioning transfers application table/sequence ownership to the non-superuser migration role and grants it schema creation rights. The runtime role receives only `SELECT`/`INSERT` on events, `SELECT`/`INSERT`/`UPDATE` on ingestion cursors, and sequence `USAGE`/`SELECT`. It receives no table `DELETE`, database ownership, role administration, or schema `CREATE`. New tables created by the migrator receive default `SELECT`/`INSERT`; additional rights, including `UPDATE` or `DELETE`, must be granted explicitly by a reviewed migration. Future sequences receive `USAGE`/`SELECT`.

`scripts/backup-db.sh` writes a custom-format dump under ignored `data/backups/` with directory mode `0700` and file mode `0600`. It checks archive readability and decompresses the dump without executing SQL. Keep a copy in the customer's approved encrypted backup location. Restore only to a separately provisioned empty PostgreSQL instance with `pg_restore --no-owner --no-privileges`, then apply role provisioning and migrations and verify row counts before switching the pilot. Never use `--clean` against the existing pilot database.
