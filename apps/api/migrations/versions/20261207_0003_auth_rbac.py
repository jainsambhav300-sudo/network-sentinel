"""Add administrator accounts and opaque API sessions."""

from alembic import op
import sqlalchemy as sa

revision = "auth_rbac_0003"
down_revision = "runtime_privileges_0002"
branch_labels = None
depends_on = None

RUNTIME = "network_sentinel_runtime"


def upgrade() -> None:
    op.create_table(
        "user_accounts",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("username", sa.String(length=254), nullable=False),
        sa.Column("password_hash", sa.String(length=255), nullable=False),
        sa.Column("role", sa.String(length=20), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.CheckConstraint(
            "role IN ('administrator', 'analyst', 'viewer')",
            name="ck_user_accounts_role",
        ),
        sa.UniqueConstraint("username", name="uq_user_accounts_username"),
    )
    op.create_table(
        "auth_sessions",
        sa.Column("token_hash", sa.String(length=64), primary_key=True),
        sa.Column(
            "user_id",
            sa.Integer(),
            sa.ForeignKey("user_accounts.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
    )
    op.create_index("ix_auth_sessions_user_id", "auth_sessions", ["user_id"])
    op.create_index("ix_auth_sessions_expires_at", "auth_sessions", ["expires_at"])

    op.execute(f"GRANT SELECT, INSERT, UPDATE ON TABLE user_accounts TO {RUNTIME}")
    op.execute(f"GRANT USAGE, SELECT ON SEQUENCE user_accounts_id_seq TO {RUNTIME}")
    op.execute(f"GRANT SELECT, INSERT, DELETE ON TABLE auth_sessions TO {RUNTIME}")


def downgrade() -> None:
    raise RuntimeError(
        "Authentication accounts and sessions contain security state; "
        "downgrade is disabled to prevent accidental data loss"
    )
