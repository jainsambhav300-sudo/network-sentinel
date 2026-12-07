"""Baseline Network Sentinel event schema.

Existing installations must verify this schema and stamp this revision once;
upgrade must not be used to recreate existing data.
"""
from alembic import op
import sqlalchemy as sa

revision = "initial_schema_0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "security_events",
        sa.Column("id", sa.Integer(), primary_key=True, nullable=False),
        sa.Column("tenant_id", sa.String(length=80), nullable=False),
        sa.Column("event_key", sa.String(length=64), nullable=False),
        sa.Column("occurred_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("event_type", sa.String(length=40), nullable=False),
        sa.Column("src_ip", sa.String(length=64), nullable=True),
        sa.Column("src_port", sa.Integer(), nullable=True),
        sa.Column("dest_ip", sa.String(length=64), nullable=True),
        sa.Column("dest_port", sa.Integer(), nullable=True),
        sa.Column("protocol", sa.String(length=24), nullable=True),
        sa.Column("alert_signature", sa.Text(), nullable=True),
        sa.Column("alert_severity", sa.Integer(), nullable=True),
        sa.Column("raw_event", sa.JSON(), nullable=False),
        sa.UniqueConstraint("tenant_id", "event_key", name="uq_security_events_tenant_event_key"),
    )
    op.create_index(
        "ix_security_events_tenant_occurred_at",
        "security_events",
        ["tenant_id", "occurred_at"],
    )
    op.create_index(
        "ix_security_events_tenant_type_severity",
        "security_events",
        ["tenant_id", "event_type", "alert_severity"],
    )
    op.create_table(
        "ingestion_cursors",
        sa.Column("tenant_id", sa.String(length=80), nullable=False),
        sa.Column("source_id", sa.String(length=512), nullable=False),
        sa.Column("byte_offset", sa.BigInteger(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("tenant_id", "source_id"),
    )


def downgrade() -> None:
    raise RuntimeError(
        "The initial schema contains telemetry; downgrade is disabled to prevent data loss"
    )
