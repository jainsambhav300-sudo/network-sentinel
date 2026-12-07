import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from scapy.all import rdpcap


SOURCE_SCRIPT = Path(__file__).with_name("generate_test_pcap.py")


class GenerateTestPcapTests(unittest.TestCase):
    def test_generator_writes_reproducible_packet_to_requested_path(self):
        with tempfile.TemporaryDirectory() as directory:
            temp_dir = Path(directory)
            script = temp_dir / "generate_test_pcap.py"
            output = temp_dir / "generated.pcap"
            shutil.copyfile(SOURCE_SCRIPT, script)

            result = subprocess.run(
                [sys.executable, str(script), "--output", str(output)],
                check=False,
                capture_output=True,
                text=True,
            )

            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertTrue(output.is_file(), result.stdout)
            packets = rdpcap(str(output))
            self.assertEqual(len(packets), 1)
            self.assertEqual(packets[0]["IP"].src, "192.0.2.10")
            self.assertEqual(packets[0]["IP"].dst, "198.51.100.20")
            self.assertEqual(packets[0]["TCP"].dport, 8080)


if __name__ == "__main__":
    unittest.main()
