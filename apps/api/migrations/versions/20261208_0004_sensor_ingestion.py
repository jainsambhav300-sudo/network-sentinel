"""Add tenant-scoped authenticated sensor identities."""

from alembic import op
import sqlalchemy as sa


revision = "sensor_ingestion_0004"
down_revision = "auth_rbac_0003"
branch_labels = None
depends_on = None

RUNTIME = "network_sentinel_runtime"


def upgrade() -> None:
    op.create_table(
        "sensors",
        sa.Column("sensor_id", sa.String(length=128), primary_key=True),
        sa.Column("tenant_id", sa.String(length=80), nullable=False),
        sa.Column("credential_hash", sa.String(length=64), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("last_seen_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
    )
    op.create_index("ix_sensors_tenant_id", "sensors", ["tenant_id"])
    op.execute(f"GRANT SELECT, UPDATE ON TABLE sensors TO {RUNTIME}")


def downgrade() -> None:
    raise RuntimeError(
        "Sensor identities contain security state; downgrade is disabled to prevent accidental data loss"
    )
