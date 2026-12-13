"""The trusted runtime export preserves the original pin and excludes executable assets."""
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'run'))
from build_skill_catalog import catalog


class SkillCatalogExport(unittest.TestCase):
    def test_exact_pinned_text_export(self):
        value = catalog()
        lock = json.loads((ROOT/'.agents/skills.lock.json').read_text())
        self.assertEqual(lock['commit'], value['revision'])
        self.assertEqual(set(lock['skills']), {s['name'] for s in value['skills']})
        self.assertEqual(18, len(value['skills']))
        for skill in value['skills']:
            self.assertFalse(skill['required'])
            self.assertFalse(skill['name'].startswith('lighthouse-'))
            self.assertEqual(lock['files'][skill['name']+'/SKILL.md'], skill['sha256'])
            for resource in skill['resources']:
                self.assertNotIn('scripts', Path(resource['name']).parts)
                self.assertEqual(hashlib.sha256(resource['content'].encode()).hexdigest(), resource['sha256'])
        self.assertEqual(value, catalog())
