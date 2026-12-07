from alembic import context
from sqlalchemy import create_engine, pool
from sqlalchemy.engine import make_url

from app.config import migration_database_url_from_env
from app.database import Base
from app import models  # noqa: F401 - register model metadata

config = context.config
target_metadata = Base.metadata


def run_migrations_offline() -> None:
    raise RuntimeError(
        "Offline migrations are disabled; provide MIGRATION_DATABASE_URL and run online"
    )


def run_migrations_online() -> None:
    url = make_url(migration_database_url_from_env())
    connectable = create_engine(
        url,
        poolclass=pool.NullPool,
        hide_parameters=True,
    )
    try:
        with connectable.connect() as connection:
            context.configure(
                connection=connection,
                target_metadata=target_metadata,
                compare_type=True,
                transaction_per_migration=True,
            )
            with context.begin_transaction():
                context.run_migrations()
    finally:
        connectable.dispose()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
