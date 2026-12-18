# Restricted Network Sentinel demo on Render + Neon

Use only a fresh, disposable Neon database and synthetic telemetry. This is an
authenticated demo, not a customer pilot. Both Render Free services have public
HTTPS endpoints. Do not proceed if network-level private access is required.
Free services can sleep; confirm current pricing and limits in both provider
dashboards before creation. Stop if either provider proposes a paid resource.
This change does not create cloud resources or deploy anything.

1. In an isolated Neon project, create an empty `network_sentinel` database.
   Using the database owner, create the two app roles with SQL (not roles with
   inherited platform-admin privileges). Give each a distinct randomly generated
   password. Scope the privileges to this new database only:
   `network_sentinel_migrator` needs CONNECT and USAGE/CREATE on public;
   `network_sentinel_runtime` needs CONNECT and USAGE on public without CREATE.
   Revoke schema CREATE from PUBLIC if present. Check that the owner can grant
   these permissions and that neither app role has privileged membership.
   The repository's local bootstrap script targets Docker Compose and must not
   be run against Neon.
2. From a trusted machine, set `MIGRATION_DATABASE_URL` in the process
   environment to the direct, non-pooler Neon connection URL as the migrator
   role. Use the `postgresql+psycopg://` dialect with TLS
   (`sslmode=verify-full`); never paste a real URL into a command or repo.
   In `apps/api` with the API dependencies installed, run
   `alembic upgrade head`. For a fresh database, do not stamp or skip
   migrations. Verify runtime table and sequence access from migrations.
   For preflight and initial administrator creation, set the runtime `DATABASE_URL`,
   `DEMO_TENANT_ID=cloud-demo`, `APP_ENV=production` and the exact HTTPS
   `WEB_ORIGINS`; run `python -m app.dbcheck` to verify runtime privileges,
   then `python -m app.provision_admin` interactively.
   Use unique demo credentials; do not use your local admin account.
3. Review Render's Blueprint in the dashboard before syncing. Confirm both
   services are Free and no database, disk, or other billed resource will be
   created. Supply `DATABASE_URL` as the runtime role URL only; never set the
   migrator or database-owner URL as a Render service variable. Set the API's
   `WEB_ORIGINS` to the exact web service HTTPS origin and the web service's
   `API_URL` to the exact API HTTPS origin. Confirm the assigned URLs after
   creation and reconcile them before smoke testing. If URLs cannot be selected
   at Blueprint creation, provision the two individual Docker services with
   the same settings, record their assigned URLs, and deploy with final values.
4. Acceptance before sharing: API health passes; signed-out users cannot read
   events; an invited user can sign in and see their role-scoped dashboard;
   logout revokes the session; one known synthetic record uploaded through a
   dedicated demo sensor is visible and a replay does not create a duplicate.
   Check that TLS and secure cookies are in use. The local CI validates the same
   application flow against disposable PostgreSQL; this does not certify the
   Render/Neon-specific network, credential, or TLS setup. Confirm no real logs or customer
   data were sent. Delete only the isolated demo resources if you abandon the
   trial. Nothing in these steps targets the local database or the main branch.
