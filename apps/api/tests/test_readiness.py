import asyncio
import tempfile
import unittest
from pathlib import Path

import httpx
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.config import Settings
from app.database import Base
from app.main import create_app


class ReadinessTests(unittest.TestCase):
    def test_database_without_schema_is_not_ready(self):
        with tempfile.TemporaryDirectory() as directory:
            engine = create_engine(f"sqlite:///{Path(directory) / 'empty.db'}")
            app = create_app(
                settings=Settings("sqlite://", "demo", Path(directory)/"missing.json", 1),
                session_factory=sessionmaker(bind=engine),
                start_ingestor=False,
            )
            async def request():
                async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
                    return await client.get("/healthz")
            try:
                response = asyncio.run(request())
                self.assertEqual(response.status_code, 503)
                self.assertEqual(response.json(), {"detail": "database not ready"})
                Base.metadata.create_all(engine)
                response = asyncio.run(request())
                self.assertEqual(response.status_code, 200)
                self.assertEqual(response.json(), {"status": "ok"})
            finally:
                engine.dispose()

    def test_partially_migrated_database_is_not_ready(self):
        with tempfile.TemporaryDirectory() as directory:
            engine = create_engine(f"sqlite:///{Path(directory) / 'partial.db'}")
            Base.metadata.create_all(engine, tables=[Base.metadata.tables["security_events"]])
            app = create_app(
                settings=Settings("sqlite://", "demo", Path(directory)/"missing.json", 1),
                session_factory=sessionmaker(bind=engine),
                start_ingestor=False,
            )
            async def request():
                async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
                    return await client.get("/healthz")
            try:
                self.assertEqual(asyncio.run(request()).status_code, 503)
            finally:
                engine.dispose()
