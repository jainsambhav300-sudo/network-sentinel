"""Test safety boundaries of local bootstrap without a database."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class BootstrapSafetyTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        scripts = self.root / "scripts"
        scripts.mkdir()
        shutil.copy(ROOT / "scripts/bootstrap-local-demo.sh", scripts)
        (self.root / ".env").write_text("test placeholder")
        bin_dir = self.root / "bin"
        bin_dir.mkdir()
        docker = bin_dir / "docker"
        docker.write_text("""#!/usr/bin/env bash
echo "$*" >> "$CALL_LOG"
case "$*" in
  *"config --format json"*) cat "$COMPOSE_CONFIG";;
  *"exec -T postgres"*) cat >/dev/null; echo "$TEST_COUNT";;
esac
""")
        docker.chmod(0o700)
        for name in ("provision-db-roles.sh", "run-demo.sh"):
            script = scripts / name
            script.write_text("#!/usr/bin/env bash\nexit 0\n")
            script.chmod(0o700)
        self.log = self.root / "calls"
        self.config = self.root / "compose.json"
        self.env = dict(os.environ, PATH=f"{bin_dir}:{os.environ['PATH']}",
                        CALL_LOG=str(self.log), COMPOSE_CONFIG=str(self.config), TEST_COUNT="2")

    def tearDown(self):
        self.temp.cleanup()

    def run_bootstrap(self, host="postgres"):
        self.config.write_text(json.dumps({"services": {
            "api": {"environment": {"APP_ENV": "development",
                "DATABASE_URL": f"postgresql://network_sentinel_runtime@{host}/network_sentinel"}},
            "migrate": {"environment": {"MIGRATION_DATABASE_URL":
                f"postgresql://network_sentinel_migrator@{host}/network_sentinel"}},
        }}))
        return subprocess.run(["bash", str(self.root/"scripts/bootstrap-local-demo.sh")],
                              capture_output=True, text=True, env=self.env)

    def test_external_database_rejected_before_any_service_start(self):
        process = self.run_bootstrap("remote.example")
        self.assertNotEqual(process.returncode, 0)
        self.assertIn("Compose-local", process.stderr)
        self.assertNotIn("up -d", self.log.read_text())

    def test_fresh_bootstrap_precreates_mount_directories_before_api(self):
        self.env["TEST_COUNT"] = "0"
        process = self.run_bootstrap()
        self.assertEqual(process.returncode, 0, process.stderr)
        self.assertTrue((self.root / "data/demo-suricata").is_dir())
        self.assertTrue((self.root / "data/demo-runs").is_dir())

    def test_existing_roles_or_tables_not_reprovisioned(self):
        process = self.run_bootstrap()
        self.assertNotEqual(process.returncode, 0)
        self.assertIn("Existing database", process.stderr)
        self.assertNotIn("run --rm", self.log.read_text())


if __name__ == "__main__":
    unittest.main()
