# Network Sentinel Production Runbook

This runbook describes a controlled pilot deployment. It does not authorize public deployment by itself.

## Target architecture

```text
Public HTTPS web
        |
        v
Next.js web proxy ---- private FastAPI ---- managed/private PostgreSQL
        ^                         ^
        |                         |
customer-site sensor       migration job only
```

Expose only the web application. Keep FastAPI and PostgreSQL private unless an approved gateway route is required for external sensor ingestion.

## Required production settings

Set these in the deployment secret manager, never in Git:

```dotenv
APP_ENV=production
WEB_ORIGINS=https://your-demo-domain.example
API_URL=http://api:8000
DATABASE_URL=postgresql+psycopg://network_sentinel_runtime:...@postgres:5432/network_sentinel
MIGRATION_DATABASE_URL=postgresql+psycopg://network_sentinel_migrator:...@postgres:5432/network_sentinel
DEMO_TENANT_ID=your-tenant-id
```

Plain provider `postgresql://` or `postgres://` PostgreSQL URLs are also accepted and normalized to psycopg 3. Use the direct endpoint for migrations and retain the provider’s TLS settings. Use separate runtime and migration credentials. Do not pass `MIGRATION_DATABASE_URL` to the running API service.

## First deployment sequence

1. Provision a separate production database or environment.
2. Create a backup and verify its readability before any schema change.
3. Provision runtime and migration roles.
4. Run Alembic migrations as a one-off job.
5. Run `python -m app.dbcheck` from the API image with the runtime environment. This read-only check verifies the actual role, schema and table privileges without reading telemetry or showing the connection URL. Resolve failures before startup.
6. Provision the first administrator interactively.
7. Start the API and web services.
8. Configure HTTPS and the exact `WEB_ORIGINS` value.
9. Run the authenticated smoke workflow.
10. Provision a sensor and store its one-time key in the sensor secret store.
11. Send one controlled EVE event and confirm dashboard visibility.

## Health checks

The API readiness endpoint succeeds only if all required application tables and columns can be queried by the runtime role. A reachable but empty or partially migrated database produces HTTP 503. The endpoint is:

```text
/healthz
```

The web service must listen on the platform-provided `PORT`. The existing Dockerfiles already use `PORT` with local defaults of 8000 and 3000.

## Backup and rollback

Before migrations or upgrades:

```bash
./scripts/backup-db.sh
```

For an application rollback, redeploy the previous image/commit and keep the database unchanged. Never reset the database volume. Database migrations require a reviewed downgrade or restore plan before execution.

## Security gates before customer access

- HTTPS certificate is valid.
- `WEB_ORIGINS` contains only the actual HTTPS origin.
- PostgreSQL is not publicly reachable.
- FastAPI is private or protected by an approved ingestion gateway.
- Runtime role cannot create or alter tables.
- No `.env`, dumps, logs, PCAPs or credentials are tracked.
- Administrator has a unique strong password.
- Backup restore has been tested separately.
- Dependency and container image scans have current reports.
- Logs contain no passwords, session cookies or sensor keys.
- Spending limits and uptime monitoring are configured.

## Known pilot limitations

- Suricata live capture must run on a customer-site sensor host or dedicated monitoring VM; an ordinary web container cannot observe customer traffic.
- Asset discovery and incident workflow persistence are not implemented in the MVP.
- Login throttling is process-local and must move to a shared gateway/store before horizontal API scaling.
