"""Tracked credentials must not inherit exclusions intended for private state."""
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class SecretInventoryTests(unittest.TestCase):
    def test_tracked_ignored_key_is_scanned_but_private_untracked_key_is_not(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / 'scripts').mkdir()
            shutil.copy(ROOT / 'scripts/check-secrets.mjs', root / 'scripts')
            shutil.copy(ROOT / '.secretlintrc.json', root)
            (root / 'node_modules').symlink_to(ROOT / 'node_modules', target_is_directory=True)
            (root / '.gitignore').write_text('*.key\nnode_modules/\n')
            subprocess.run(['git', 'init', '-q', str(root)], check=True)
            subprocess.run(['git', 'add', '.'], cwd=root, check=True)
            # Construct a synthetic marker to test detection; no real key material.
            (root / 'review.key').write_text('-----BEGIN ' + 'PRIVATE KEY-----\n'
                                           + 'MI' + 'A' * 130 + '\n-----END '
                                           + 'PRIVATE KEY-----\n')
            command = ['node', 'scripts/check-secrets.mjs']
            private = subprocess.run(command, cwd=root, capture_output=True, text=True)
            self.assertEqual(0, private.returncode, private.stdout + private.stderr)
            subprocess.run(['git', 'add', '-f', 'review.key'], cwd=root, check=True)
            tracked = subprocess.run(command, cwd=root, capture_output=True, text=True)
            self.assertNotEqual(0, tracked.returncode)
            self.assertIn('PrivateKey', tracked.stdout + tracked.stderr)
