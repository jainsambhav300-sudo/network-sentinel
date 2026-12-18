# Network Sentinel — Project Status

## Current phase

Local demo release hardening and restricted cloud-demo preparation.

## Implemented and verified

- Docker Compose stack for PostgreSQL 16, offline Suricata replay, FastAPI and Next.js.
- Synthetic TCP PCAP generation and controlled Suricata SID 1000001 detection.
- Incremental EVE JSON ingestion with durable tenant-scoped cursors.
- PostgreSQL event persistence and tenant-scoped dashboard, alert and event APIs.
- Server-side opaque sessions with scrypt password hashes and secure cookie handling.
- Administrator, Analyst and Viewer roles enforced by the API and reflected in navigation.
- Administrator provisioning and user administration with session revocation on access changes.
- Security Overview with live event totals, alert severity, activity, source status and recent alerts.
- Alert and event search, filters, pagination, detail views and raw EVE inspection.
- Responsive application shell with desktop sidebar and mobile navigation drawer.
- Runtime/migration database credential separation and documented backup workflow.
- Sensor-authenticated ingestion endpoint for controlled external replay.
- Backend regression suite, frontend lint/typecheck and Node 22 production Docker build.
- GitHub Actions full disposable PostgreSQL / Suricata / FastAPI / Next.js demo passed at commit `5b54180`: login, stored controlled detection, overview and detail routes. See [CI run](https://github.com/jainsambhav300-sudo/network-sentinel/actions/runs/50371815111).
- Fresh-install bootstrap and schema-aware readiness; runtime database privilege preflight and authenticated sensor gateway verification added (pending latest CI).

## Known pilot limitations

- Sensor capture is offline PCAP replay for the local demo; live packet capture requires a customer-site sensor host.
- Asset discovery is not implemented; the Network Assets page intentionally reports that capability as unavailable.
- Investigations do not yet have incident persistence, assignment or acknowledgement workflows.
- Login throttling is process-local and must move to a shared gateway/store before API scaling.
- Python dependency and container vulnerability scans require a network-enabled CI/security workstation because `pip-audit`, Trivy and Grype are not installed locally.
- Exact 1440px, 1366px, 768px and 390px automated viewport runs still require a browser test runner with viewport control.

## Recommended next milestone

Complete the latest CI run including the sensor authorization, duplicate delivery and tenant-persistence checks. A restricted Render/Neon demo is prepared in [RENDER_NEON_DEMO.md](RENDER_NEON_DEMO.md) but requires provider setup and live acceptance before sharing. No customer production deployment is certified. Dependency/image security scans, restore drill, shared throttling and browser viewport tests remain pilot gates.

## Operating principles

- Keep the initial architecture lean and deterministic.
- Never store secrets, credentials, telemetry dumps or PCAPs in Git.
- Keep PostgreSQL and the API private in cloud deployments.
- Do not claim production readiness from UI polish alone; complete the pilot security and operational controls first.
