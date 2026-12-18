import asyncio
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from sqlalchemy import create_engine, inspect
from sqlalchemy.orm import sessionmaker

from app.config import Settings, migration_database_url_from_env
from app.main import create_app


class DatabaseCredentialConfigTests(unittest.TestCase):
    @patch.dict(os.environ, {}, clear=True)
    def test_runtime_database_url_is_required(self):
        with self.assertRaisesRegex(ValueError, "DATABASE_URL is required"):
            Settings.from_env()

    @patch.dict(
        os.environ,
        {"DATABASE_URL": "postgresql+psycopg://network_sentinel_migrator@db/network_sentinel"},
        clear=True,
    )
    def test_runtime_configuration_rejects_migration_role(self):
        with self.assertRaisesRegex(ValueError, "runtime database role"):
            Settings.from_env()

    @patch.dict(
        os.environ,
        {"DATABASE_URL": "postgresql+psycopg://sentinel@db/network_sentinel"},
        clear=True,
    )
    def test_runtime_configuration_rejects_admin_role(self):
        with self.assertRaisesRegex(ValueError, "runtime database role"):
            Settings.from_env()

    @patch.dict(os.environ, {"DATABASE_URL": "postgresql+psycopg://network_sentinel_runtime@db/network_sentinel"}, clear=True)
    def test_runtime_configuration_does_not_need_migration_url(self):
        self.assertEqual(Settings.from_env().database_url, "postgresql+psycopg://network_sentinel_runtime@db/network_sentinel")


    @patch.dict(os.environ, {}, clear=True)
    def test_migration_database_url_is_required_only_for_migrations(self):
        with self.assertRaisesRegex(ValueError, "MIGRATION_DATABASE_URL is required"):
            migration_database_url_from_env()

    @patch.dict(
        os.environ,
        {"MIGRATION_DATABASE_URL": "postgresql+psycopg://network_sentinel_runtime@db/network_sentinel"},
        clear=True,
    )
    def test_migration_configuration_rejects_runtime_role(self):
        with self.assertRaisesRegex(ValueError, "migration database role"):
            migration_database_url_from_env()


    @patch.dict(os.environ, {"DATABASE_URL": "postgresql://network_sentinel_runtime:example%40password@db/network_sentinel?sslmode=require"}, clear=True)
    def test_managed_provider_url_is_normalized_for_psycopg3(self):
        self.assertEqual(Settings.from_env().database_url, "postgresql+psycopg://network_sentinel_runtime:example%40password@db/network_sentinel?sslmode=require")

    @patch.dict(os.environ, {"MIGRATION_DATABASE_URL": "postgres://network_sentinel_migrator@db/network_sentinel"}, clear=True)
    def test_legacy_provider_migration_url_is_normalized(self):
        self.assertEqual(migration_database_url_from_env(), "postgresql+psycopg://network_sentinel_migrator@db/network_sentinel")

    @patch.dict(os.environ, {"DATABASE_URL": "mysql://network_sentinel_runtime@db/network_sentinel"}, clear=True)
    def test_unsupported_database_dialect_fails_closed(self):
        with self.assertRaisesRegex(ValueError, "PostgreSQL"):
            Settings.from_env()


class ApiSchemaLifecycleTests(unittest.TestCase):
    def test_api_startup_does_not_create_or_migrate_schema(self):
        with tempfile.TemporaryDirectory() as directory:
            engine = create_engine(f"sqlite:///{Path(directory) / 'empty.db'}")
            settings = Settings(
                database_url="sqlite://",
                tenant_id="pilot",
                eve_log_path=Path(directory) / "missing-eve.json",
                ingest_interval=1,
            )
            app = create_app(
                settings=settings,
                session_factory=sessionmaker(bind=engine),
                start_ingestor=False,
            )

            async def start_and_stop():
                async with app.router.lifespan_context(app):
                    pass

            asyncio.run(start_and_stop())
            self.assertEqual(inspect(engine).get_table_names(), [])
            engine.dispose()


if __name__ == "__main__":
    unittest.main()
