\getenv admin_password NS_ADMIN_PASSWORD
\getenv runtime_password NS_RUNTIME_PASSWORD
\getenv migration_password NS_MIGRATION_PASSWORD

BEGIN;
CREATE ROLE network_sentinel_migrator LOGIN NOINHERIT NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS PASSWORD :'migration_password';
CREATE ROLE network_sentinel_runtime LOGIN NOINHERIT NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS PASSWORD :'runtime_password';
GRANT CONNECT ON DATABASE network_sentinel TO network_sentinel_migrator, network_sentinel_runtime;
GRANT USAGE, CREATE ON SCHEMA public TO network_sentinel_migrator;
GRANT USAGE ON SCHEMA public TO network_sentinel_runtime;
REVOKE CREATE ON SCHEMA public FROM network_sentinel_runtime;
REVOKE CREATE ON SCHEMA public FROM PUBLIC;
DO $block$
BEGIN
    IF to_regclass('public.security_events') IS NOT NULL THEN
        ALTER TABLE public.security_events OWNER TO network_sentinel_migrator;
    END IF;
    IF to_regclass('public.ingestion_cursors') IS NOT NULL THEN
        ALTER TABLE public.ingestion_cursors OWNER TO network_sentinel_migrator;
    END IF;
    IF to_regclass('public.security_events_id_seq') IS NOT NULL THEN
        ALTER SEQUENCE public.security_events_id_seq OWNER TO network_sentinel_migrator;
    END IF;
END
$block$;
ALTER ROLE sentinel WITH PASSWORD :'admin_password';
COMMIT;
