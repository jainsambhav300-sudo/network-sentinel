# Dependency security audit

Audit date: 2026-12-14

## Scope

The audit covers the Python API dependencies in `apps/api/requirements.txt`, the Next.js application dependencies in `apps/web/package.json` and the local Docker images used by Compose.

## Results

- `npm audit --omit=dev --audit-level=high`: 0 production vulnerabilities reported.
- `pip-audit`: not available in the local API environment, so Python advisory resolution was not independently verified by that tool.
- Container image scan: no `trivy` or `grype` executable is installed, so image CVE scanning remains outstanding.
- The web build uses Node 22 in Docker. The host Node 18 runtime is not supported by Next.js 16 and should not be used for production builds.

## Current manifests

- API: FastAPI, Uvicorn, Pydantic, SQLAlchemy, Psycopg, Alembic and Argon2/bcrypt support are pinned in `apps/api/requirements.txt`.
- Web: Next.js 16, React 19, TypeScript, ESLint and Tailwind tooling are locked by `apps/web/package-lock.json`.
- PostgreSQL: Compose uses the PostgreSQL 16 Alpine image.

## Follow-up before cloud deployment

1. Run `pip-audit` in a network-enabled CI or security workstation and review every direct/transitive advisory.
2. Scan the exact API and web images with Trivy or Grype and retain the reports as release artifacts.
3. Prefer small, reviewed dependency updates; do not apply automatic major-version upgrades during a demo release.
4. Re-run backend tests, frontend lint/typecheck/build and image scans after any update.
