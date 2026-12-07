# Network Sentinel — Project Status

## Current Phase
Phase 2: Local telemetry demo.

## Implemented
- Local Docker Compose stack for PostgreSQL, Suricata offline replay, FastAPI and Next.js.
- Synthetic TCP SYN PCAP generation that writes to a chosen temporary path.
- Incremental EVE JSON ingestion with durable tenant-scoped cursors.
- PostgreSQL event persistence with tenant-scoped dashboard and event APIs.
- Dashboard metrics, severity counts, activity chart and recent alerts sourced from the API.
- Local-only service bindings and a separate demo tenant ID.

## Pending
- Authentication and authorization with tenant identity derived from a trusted principal.
- Schema migrations and production database lifecycle.
- Live packet capture and sensor fleet management.
- Event retention, pagination and operational monitoring.
- Alert acknowledgement, incident workflow and investigations.
- OpenSearch-backed event search and production deployment configuration.

## Development Principles
- Keep the initial architecture lean.
- Use deterministic detections first.
- Test every ingestion and detection component.
- Do not store secrets in Git.
- Do not deploy externally without explicit approval.
