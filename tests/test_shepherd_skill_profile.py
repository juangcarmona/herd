"""The documented development profile can start Shepherd with its required skill."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class ShepherdSkillProfile(unittest.TestCase):
    def test_profile_supplies_catalog_and_native_validation_starts_no_service(self):
        with tempfile.TemporaryDirectory() as temporary:
            directory = Path(temporary) / 'profile'
            result = subprocess.run([sys.executable, str(ROOT / 'run/local_profile.py'),
                                     '--agent', 'shepherd', '--directory', str(directory)],
                                    capture_output=True, text=True, timeout=10)
            self.assertEqual(0, result.returncode, result.stderr)
            config = json.loads((directory / 'runtime.json').read_text())
            self.assertEqual(str(ROOT / '.state/runtime-skills.json'), config.get('skillCatalogFile'))
            environment = {**os.environ, 'HERD_RUNTIME_CONFIG': str(directory / 'runtime.json')}
            environment.pop('HERD_AGENT_CATALOG', None)
            check = subprocess.run(['dotnet', str(ROOT / 'src/Herd.ControlPlane/bin/Debug/net10.0/Herd.ControlPlane.dll'),
                                    '--render-timers', str(directory / 'rendered')],
                                   env=environment, capture_output=True, text=True, timeout=15)
            self.assertEqual(0, check.returncode, check.stderr)
            self.assertFalse(Path(config['socketPath']).exists())
            self.assertFalse(Path(config['stateDirectory']).exists())
