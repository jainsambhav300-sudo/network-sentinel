"""Exercise the setup CLI in an isolated directory without Docker."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts/init-demo-env.py"


class DemoEnvironmentTests(unittest.TestCase):
    def test_new_file_has_three_unique_private_credentials(self):
        with tempfile.TemporaryDirectory() as work:
            path = Path(work) / ".env"
            proc = subprocess.run([sys.executable, str(SCRIPT), "--output", str(path)],
                                  capture_output=True, text=True)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertEqual(path.stat().st_mode & 0o777, 0o600)
            values = dict(line.split("=", 1) for line in path.read_text().splitlines()
                          if line and not line.startswith("#"))
            from urllib.parse import urlsplit
            secrets = [values["POSTGRES_PASSWORD"],
                       urlsplit(values["DATABASE_URL"]).password,
                       urlsplit(values["MIGRATION_DATABASE_URL"]).password]
            self.assertTrue(all(len(secret) >= 32 for secret in secrets))
            self.assertEqual(len(set(secrets)), 3)
            self.assertTrue(all(secret not in proc.stdout + proc.stderr for secret in secrets))

    def test_existing_file_is_never_overwritten(self):
        with tempfile.TemporaryDirectory() as work:
            path = Path(work) / ".env"
            path.write_text("existing configuration")
            os.chmod(path, 0o600)
            proc = subprocess.run([sys.executable, str(SCRIPT), "--output", str(path)],
                                  capture_output=True, text=True)
            self.assertNotEqual(proc.returncode, 0)
            self.assertEqual(path.read_text(), "existing configuration")

    def test_symlink_is_never_followed(self):
        with tempfile.TemporaryDirectory() as work:
            target = Path(work) / "target"
            target.write_text("unchanged")
            path = Path(work) / ".env"
            path.symlink_to(target)
            proc = subprocess.run([sys.executable, str(SCRIPT), "--output", str(path)],
                                  capture_output=True, text=True)
            self.assertNotEqual(proc.returncode, 0)
            self.assertEqual(target.read_text(), "unchanged")


if __name__ == "__main__":
    unittest.main()
