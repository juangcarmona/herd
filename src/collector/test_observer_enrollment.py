import importlib.util
from pathlib import Path
import shlex
import subprocess
import tempfile
import unittest

spec = importlib.util.spec_from_file_location("prepare_lan_observer", Path(__file__).resolve().parents[2] / "run/prepare_lan_observer.py")
setup = importlib.util.module_from_spec(spec)
spec.loader.exec_module(setup)


class RestrictedEnrollmentTests(unittest.TestCase):
    def test_oversized_and_multiline_key_records_are_rejected(self):
        with self.assertRaises(ValueError):
            setup.authorization("x" * 8192, "ssh-ed25519 synthetic test")
        with self.assertRaises(ValueError):
            setup.authorization("fixed", "ssh-ed25519 synthetic test\nsecond key")

    def test_installer_preserves_existing_keys_and_quotes_public_data(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            ssh = root / ".ssh"
            ssh.mkdir()
            keys = ssh / "authorized_keys"
            keys.write_text("# existing key without final newline")
            marker = root / "unwanted-execution"
            authorized = "restrict,command=\"fixed\" ssh-ed25519 synthetic '; touch " + str(marker) + "; #"
            command = setup.enrollment_command({"user": "observer", "address": "192.168.20.2"}, {"hostname": "home-host"}, authorized)
            # Exercise the exact remote shell quoting without SSH or the host/ping preflight.
            remote = "set -eu; true; umask 077;" + shlex.split(command)[2].split("; umask 077;", 1)[1]
            remote = remote.replace("$HOME/.ssh", str(ssh))
            subprocess.run(["bash", "-c", remote], check=True)
            first = keys.read_text()
            self.assertTrue(first.startswith("# existing key without final newline\n"))
            self.assertIn(authorized, first.splitlines())
            subprocess.run(["bash", "-c", remote], check=True)
            self.assertEqual(first, keys.read_text())
            self.assertFalse(marker.exists())
            self.assertEqual(0o600, keys.stat().st_mode & 0o777)


if __name__ == "__main__":
    unittest.main()
