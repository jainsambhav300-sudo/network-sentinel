# Network Sentinel

Network Sentinel is a modular network security information and event management (SIEM) demo. It replays a synthetic packet through Suricata, ingests EVE JSON records into PostgreSQL through FastAPI, and displays tenant-scoped telemetry in Next.js.

## Local demo

Requirements: WSL2 Ubuntu, Docker Desktop with WSL integration, Docker Compose, and internet access for the first image build.

From the repository root in Ubuntu:

```bash
# First run with a fresh local database:
./scripts/bootstrap-local-demo.sh

# Subsequent runs with initialized database:
# ./scripts/run-demo.sh
```

The demo binds only to loopback. For a fresh empty checkout, run `./scripts/bootstrap-local-demo.sh` once; it creates private configuration, provisions database roles, migrates the schema and prompts for an administrator. Existing installations use the run command. Open http://localhost:3000 and sign in with that account. Only the health endpoint is public; telemetry APIs require an authenticated session.


- Dashboard: http://localhost:3000
- API health: http://localhost:8000/healthz

The Suricata container generates a one-packet controlled PCAP under `/tmp`, runs local test rule SID 1000001, and writes EVE output to a unique ignored directory under `data/demo-runs/`. The script waits for PostgreSQL and FastAPI, prompts for administrator credentials without echoing the password, and verifies that the current run's exact EVE alert timestamp is present in the authenticated tenant API and dashboard. The API ingests complete JSON lines incrementally and persists them in PostgreSQL.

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

The demo uses a fixed tenant ID from `DEMO_TENANT_ID`, scopes all event queries by that tenant, and keeps PostgreSQL private to the Compose network. API and dashboard ports bind to `127.0.0.1`. Authentication is single-tenant and role-based; do not expose or deploy the demo publicly. Production multi-tenant access must derive tenant identity from an authenticated principal before enabling multiple tenants.

See [Project Status](docs/PROJECT_STATUS.md).

For a repeatable customer or investor walkthrough, use the [Demo Guidebook](docs/DEMO_GUIDEBOOK.md). For a controlled pilot deployment, use the [Production Runbook](docs/PRODUCTION_RUNBOOK.md).

## Database credentials and migrations

The API uses `DATABASE_URL` with the `network_sentinel_runtime` role. Standard `postgresql://` and legacy `postgres://` provider URLs are normalized to the installed psycopg 3 driver; preserve the provider TLS query options. The separate `MIGRATION_DATABASE_URL` is used only by the one-off migration container; it is never included in the API service environment. The PostgreSQL bootstrap administrator credential is used only by the database service and one-time role provisioning. Keep all three values in the ignored, owner-readable `.env` file or a deployment secret manager. Compose has no credential defaults and the API refuses a missing runtime URL or a URL naming the migration role.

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

## Restricted Railway demo preparation

The cloud demo uses a separate Railway environment and PostgreSQL database. Keep the local `.env`, database volume and administrator account separate. Deploy the web service publicly, keep the API and PostgreSQL services private, and set `API_URL` on the web service to the API's Railway private hostname. Set `APP_ENV=production` and `WEB_ORIGINS` to the exact HTTPS web origin; production rejects missing or non-HTTPS origins and uses a secure `__Host-ns_session` cookie.

Run migrations as a one-off operation with `MIGRATION_DATABASE_URL`; never add that variable to the API service. After applying the sensor migration, provision a sensor with the migration identity:

```bash
MIGRATION_DATABASE_URL='postgresql+psycopg://network_sentinel_migrator:REDACTED@private-host:5432/network_sentinel' \
  PYTHONPATH=apps/api apps/api/.venv/bin/python -m app.provision_sensor --sensor-id demo-sensor-1 --tenant-id demo
```

The command prints the generated sensor key once. Store it in the controlled replay sender and do not commit it. Send Suricata EVE JSON over HTTPS to `/api/ingest/sensors/<sensor-id>/events` using the `X-Sensor-Key` header. The endpoint accepts a single event or a batch of up to 500 events, rejects payloads over 1 MiB, validates timestamps and event types, scopes the tenant from the registered sensor, and treats repeated canonical events as duplicates. The current local Suricata Compose job remains an offline PCAP replay and is not a cloud network sensor.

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


## Authentication and roles

Network Sentinel now uses server-side opaque sessions. Passwords are stored as salted scrypt hashes; the browser receives only a random `HttpOnly`, `SameSite=Lax` session cookie. The cookie expires after 8 hours and is checked against the PostgreSQL session table on every protected API request. In non-development environments the cookie uses the `__Host-` prefix and `Secure`; configure `APP_ENV=production` and HTTPS-only `WEB_ORIGINS` before running behind a trusted TLS proxy.

There is no default administrator account or password. After applying migrations, create the first administrator interactively. The password is prompted without echo and never passed as a command-line argument:

```bash
docker compose run --rm --no-deps -it api python -m app.provision_admin
```

The command refuses to create another initial administrator once an active administrator exists. Use **User Administration** in the dashboard to create later accounts, assign roles, reset passwords, or disable access. Disabled, demoted, or password-reset users have their active sessions revoked. The last active administrator cannot be disabled or demoted.

| Role | API permissions |
| --- | --- |
| Administrator | Dashboard, alerts/events, user list/create/update, all current pages |
| Analyst | Dashboard, alert/event search and detail, current investigation views |
| Viewer | Read-only security overview/dashboard |

Every telemetry API route requires an authenticated role. Dashboard data is available to all roles; event search and detail require administrator or analyst; account management requires administrator. The health endpoint remains public for container health checks. The Next.js server-side proxy forwards same-origin requests and session cookies to FastAPI; FastAPI validates the browser Origin on login, logout, and user changes. The API does not enable cross-origin browser access.

Login throttling is process-local for this single-instance pilot: 5 failures per username/source and 20 per source in a rolling 15-minute window. It resets when the API process restarts and is not shared across replicas. Before scaling beyond one API process, move throttling to a shared store or enforce it at a trusted gateway. API authentication is not a substitute for HTTPS; production deployments must terminate TLS at a trusted proxy and keep the API/database network private.

For an existing database, create and verify a backup before applying the auth migration:

```bash
./scripts/backup-db.sh
docker compose build migrate
docker compose run --rm --no-deps migrate alembic upgrade head
docker compose build api
docker compose up -d --no-deps api
```

Do not run privileged migrations during API startup. New login and user management secrets are not added to .env; set only the environment-specific APP_ENV and WEB_ORIGINS. Keep .env owner-readable and excluded from Git.
