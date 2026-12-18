"""Read-only PostgreSQL preflight for a migrated Network Sentinel database."""

import sys
from collections.abc import Mapping

from sqlalchemy import text
from sqlalchemy.engine import Connection

from app.config import MIGRATION_ROLE_NAME, RUNTIME_ROLE_NAME, Settings
from app.database import build_engine

REQUIRED_TABLE_PRIVILEGES = {
    "security_events": {"SELECT", "INSERT"},
    "ingestion_cursors": {"SELECT", "INSERT", "UPDATE"},
    "user_accounts": {"SELECT", "INSERT", "UPDATE"},
    "auth_sessions": {"SELECT", "INSERT", "DELETE"},
    "sensors": {"SELECT", "UPDATE"},
}
ALL_TABLE_PRIVILEGES = {"SELECT", "INSERT", "UPDATE", "DELETE", "TRUNCATE", "REFERENCES", "TRIGGER"}
REQUIRED_SEQUENCES = ("security_events_id_seq", "user_accounts_id_seq")
FORBIDDEN_FLAGS = (
    "superuser", "create_role", "create_db", "replication", "bypass_rls",
    "migration_membership", "schema_create", "database_create",
)


def check_policy(
    role: str,
    flags: Mapping[str, bool],
    table_rights: Mapping[str, set[str]],
    sequence_usage: Mapping[str, bool],
) -> list[str]:
    failures = []
    if role != RUNTIME_ROLE_NAME:
        failures.append("runtime role identity does not match")
    for flag in FORBIDDEN_FLAGS:
        if flags.get(flag):
            failures.append(f"runtime role unexpectedly allows {flag}")
    if not flags.get("schema_usage"):
        failures.append("runtime role lacks schema USAGE")
    for table, required in REQUIRED_TABLE_PRIVILEGES.items():
        actual = table_rights.get(table, set())
        allowed = required | ({"INSERT"} if table == "sensors" else set())
        for privilege in sorted(required - actual):
            failures.append(f"{table} missing {privilege}")
        for privilege in sorted(actual - allowed):
            failures.append(f"{table} unexpectedly allows {privilege}")
    for sequence in REQUIRED_SEQUENCES:
        if not sequence_usage.get(sequence):
            failures.append(f"{sequence} missing USAGE")
    return failures


def inspect_database(connection: Connection) -> list[str]:
    connection.execute(text("SET TRANSACTION READ ONLY"))
    connection.execute(text("SET LOCAL statement_timeout = '5s'"))
    row = connection.execute(
        text("""
        SELECT current_user AS role, rolsuper AS superuser,
          rolcreaterole AS create_role, rolcreatedb AS create_db,
          rolreplication AS replication, rolbypassrls AS bypass_rls,
          pg_has_role(current_user, :migrator, 'MEMBER') AS migration_membership,
          has_schema_privilege(current_user, 'public', 'USAGE') AS schema_usage,
          has_schema_privilege(current_user, 'public', 'CREATE') AS schema_create,
          has_database_privilege(current_user, current_database(), 'CREATE') AS database_create
        FROM pg_roles WHERE rolname = current_user
        """),
        {"migrator": MIGRATION_ROLE_NAME},
    ).mappings().one()
    table_rights = {}
    for table in REQUIRED_TABLE_PRIVILEGES:
        table_rights[table] = {
            privilege
            for privilege in ALL_TABLE_PRIVILEGES
            if connection.execute(
                text("SELECT has_table_privilege(current_user, to_regclass(:name), :privilege)"),
                {"name": f"public.{table}", "privilege": privilege},
            ).scalar()
        }
    sequence_usage = {
        sequence: bool(connection.execute(
            text("SELECT has_sequence_privilege(current_user, to_regclass(:name), 'USAGE')"),
            {"name": f"public.{sequence}"},
        ).scalar())
        for sequence in REQUIRED_SEQUENCES
    }
    return check_policy(row["role"], row, table_rights, sequence_usage)


def main() -> int:
    engine = None
    try:
        engine = build_engine(Settings.from_env().database_url)
        with engine.connect() as connection:
            failures = inspect_database(connection)
    except Exception:
        # Connection/driver exceptions can contain sensitive provider details.
        print("FAIL: database preflight could not complete. Check connectivity, TLS, roles and migrations.", file=sys.stderr)
        return 1
    finally:
        if engine is not None:
            engine.dispose()
    if failures:
        for failure in failures:
            print(f"FAIL: {failure}", file=sys.stderr)
        return 1
    print("PASS: PostgreSQL runtime identity, schema and table privileges")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
