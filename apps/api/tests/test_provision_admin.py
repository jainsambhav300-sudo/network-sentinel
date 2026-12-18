import io
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from app.config import Settings
from app.database import Base
from app.models import UserAccount
from app.provision_admin import main


class ProvisionAdminTests(unittest.TestCase):
    def test_stdin_mode_creates_only_first_admin(self):
        with tempfile.TemporaryDirectory() as directory:
            engine = create_engine(f"sqlite:///{Path(directory)/'admin.db'}")
            Base.metadata.create_all(engine)
            settings = Settings("sqlite://", "demo", Path(directory)/"missing.json", 1)
            password = "test-only-strong-password"
            with patch("app.provision_admin.Settings.from_env", return_value=settings), \
                 patch("app.provision_admin.build_engine", return_value=engine), \
                 patch("sys.stdin", io.StringIO(f"ci-admin\n{password}\n{password}\n")), \
                 patch("sys.stdout", new_callable=io.StringIO) as output:
                self.assertEqual(main(["--stdin"]), 0)
                self.assertNotIn(password, output.getvalue())
            with Session(engine) as session:
                user = session.scalar(select(UserAccount))
                self.assertEqual(user.username, "ci-admin")
                self.assertEqual(user.role, "administrator")
                self.assertNotEqual(user.password_hash, password)
            with patch("app.provision_admin.Settings.from_env", return_value=settings), \
                 patch("app.provision_admin.build_engine", return_value=engine), \
                 patch("sys.stdin", io.StringIO("other-admin\npassword\npassword\n")):
                self.assertEqual(main(["--stdin"]), 1)
            engine.dispose()
