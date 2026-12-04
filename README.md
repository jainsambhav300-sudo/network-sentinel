# Network Sentinel

Network Sentinel is a modular Network Security Information and Event
Management (SIEM) platform.

## Objectives

- Collect network and system security events.
- Normalize events into a consistent schema.
- Detect suspicious activity using deterministic detection rules.
- Correlate related security events.
- Generate actionable alerts and incidents.
- Provide an analyst dashboard and investigation workflow.
- Introduce AI-assisted investigation as an optional capability.

## Initial Technology Stack

| Component | Technology |
|---|---|
| Frontend | Next.js + TypeScript |
| Backend | Python + FastAPI |
| Network IDS | Suricata |
| Event Search | OpenSearch |
| Application Database | PostgreSQL |
| Detection Engine | Python |
| Containerization | Docker Compose |

## Architecture Principles

- Modular monolith initially.
- Deterministic detection before AI-assisted analysis.
- Explicit separation of event storage and application metadata.
- Secure-by-default configuration.
- Tenant isolation as a commercial architecture requirement.
- No automated destructive response actions without authorization.

## Development Status

Initial environment and repository setup.

See [Project Status](docs/PROJECT_STATUS.md).

## Security

Never commit credentials, API keys, private certificates,
production logs or sensitive packet captures.

See `.env.example` for configuration placeholders.
