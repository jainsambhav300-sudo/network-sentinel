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
