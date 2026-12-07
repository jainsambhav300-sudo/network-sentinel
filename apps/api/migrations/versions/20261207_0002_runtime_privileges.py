"""Grant limited runtime data privileges and safe defaults."""
from alembic import op

revision = "runtime_privileges_0002"
down_revision = "initial_schema_0001"
branch_labels = None
depends_on = None

MIGRATOR = "network_sentinel_migrator"
RUNTIME = "network_sentinel_runtime"


def upgrade() -> None:
    op.execute(f"GRANT USAGE ON SCHEMA public TO {RUNTIME}")
    op.execute(f"GRANT SELECT, INSERT ON TABLE security_events TO {RUNTIME}")
    op.execute(f"GRANT SELECT, INSERT, UPDATE ON TABLE ingestion_cursors TO {RUNTIME}")
    op.execute(f"GRANT USAGE, SELECT ON SEQUENCE security_events_id_seq TO {RUNTIME}")
    op.execute(
        f"ALTER DEFAULT PRIVILEGES FOR ROLE {MIGRATOR} IN SCHEMA public "
        f"GRANT SELECT, INSERT ON TABLES TO {RUNTIME}"
    )
    op.execute(
        f"ALTER DEFAULT PRIVILEGES FOR ROLE {MIGRATOR} IN SCHEMA public "
        f"GRANT USAGE, SELECT ON SEQUENCES TO {RUNTIME}"
    )


def downgrade() -> None:
    op.execute(f"REVOKE SELECT, INSERT ON TABLE security_events FROM {RUNTIME}")
    op.execute(f"REVOKE SELECT, INSERT, UPDATE ON TABLE ingestion_cursors FROM {RUNTIME}")
    op.execute(f"REVOKE USAGE, SELECT ON SEQUENCE security_events_id_seq FROM {RUNTIME}")
    op.execute(
        f"ALTER DEFAULT PRIVILEGES FOR ROLE {MIGRATOR} IN SCHEMA public "
        f"REVOKE SELECT, INSERT ON TABLES FROM {RUNTIME}"
    )
    op.execute(
        f"ALTER DEFAULT PRIVILEGES FOR ROLE {MIGRATOR} IN SCHEMA public "
        f"REVOKE USAGE, SELECT ON SEQUENCES FROM {RUNTIME}"
    )
