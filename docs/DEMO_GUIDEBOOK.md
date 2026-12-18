# Network Sentinel Demo Guidebook

This guide is for a customer, investor or pilot demonstration of the local Network Sentinel MVP.

## What the demo shows

Network Sentinel replays a controlled Suricata PCAP, ingests the resulting EVE JSON into FastAPI, persists tenant-scoped events in PostgreSQL and renders the results in the authenticated Next.js dashboard.

The generated detection uses SID `1000001` and is deliberately labelled **CONTROLLED DEMO** in the UI. It is demonstration traffic, not a customer incident.

## Demo prerequisites

- Ubuntu/WSL2 or a Linux host
- Docker Engine and Docker Compose
- Repository checkout
- Python 3 and curl
- For a previously initialized database: a provisioned administrator and private `.env`

Never share `.env`, passwords, session cookies, database dumps or sensor keys with attendees.

## Start the demo

For a new checkout with an empty local database, from the repository root:

```bash
./scripts/bootstrap-local-demo.sh
```

This creates a private local configuration with three unique random database passwords, initializes PostgreSQL roles, applies the schema, prompts for an administrator, and runs the demo. It refuses to change an already provisioned database. For an existing initialized demo, use:

```bash
./scripts/run-demo.sh
```

If bootstrapping is interrupted, inspect the failing stage before resuming. Never remove an existing database volume to retry. If roles were created but the database is still empty, continue from `docker compose run --rm --no-deps --build migrate`, then provision the first administrator and run the demo. If application tables exist, follow the production runbook and back up before schema changes.

The script builds/starts the stack, waits for PostgreSQL and FastAPI, runs the controlled Suricata replay and executes authenticated smoke checks.

Open:

- Dashboard: `http://localhost:3000`
- API health: `http://localhost:8000/healthz`

The API and database are loopback/private-only in the local demo.

## Five-minute presenter flow

1. **Security Overview** — point out the live event count, alert count, severity distribution, activity timeline and EVE source status.
2. **Security Alerts** — search for `NETWORK-SENTINEL`, show the `CONTROLLED DEMO` label and open one alert.
3. **Alert detail** — show signature, severity, source/destination, protocol, timestamp and expandable raw EVE JSON.
4. **Event Explorer** — filter `alert` and `flow`, then open an event detail page.
5. **Network Assets** — explain that asset discovery is intentionally not fabricated and is planned for the sensor/visibility phase.
6. **Sensors** — show the current tenant/ingestion capability and explain the difference between offline replay and a live customer-site sensor.
7. **Investigations** — explain that the MVP exposes investigation context but does not yet persist incident workflow state.
8. **User Administration** — if demonstrating administration, create or show Analyst and Viewer access; do not create accounts with attendee personal data.
9. **Logout** — sign out to demonstrate session termination.

## Role demonstration

- **Administrator:** dashboard, alerts/events, details, all current pages and user administration.
- **Analyst:** dashboard, alerts/events, details and investigation views; no user administration.
- **Viewer:** read-only security overview.

Use temporary local accounts for demonstrations and disable them afterwards.

## Telemetry explanation

Every run creates a new controlled detection with its own EVE timestamp and flow ID. Replaying the fixture creates additional demonstration records; it does not merge or delete existing events. Repeated polling of the same EVE line is idempotent.

## Troubleshooting

```bash
docker compose ps
docker compose logs --tail=100 api
docker compose logs --tail=100 web
curl -i http://127.0.0.1:8000/healthz
```

If the browser shows an expired session, sign in again. If the API is unavailable, restart only the application services:

```bash
docker compose up --build -d api web
```

Do not use `docker compose down -v`; that removes the PostgreSQL volume.

## Stop the demo

```bash
docker compose down
```

This preserves the database volume and generated telemetry. Cleanup is a separate, deliberate operation.

## Demo boundaries

This is a local MVP demonstration, not a production security certification. Live packet capture, customer-site sensor deployment, incident workflow persistence, shared login throttling and independent dependency/image scanning remain pilot-hardening work.
