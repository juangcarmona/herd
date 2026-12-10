"""Keep the pinned runtime catalog separate from Lighthouse engineering methods."""
import contextlib
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import tempfile
import unittest

SPEC = importlib.util.spec_from_file_location('verify_skills', Path(__file__).resolve().parents[1] / 'run/verify_skills.py')
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class SkillOwnershipTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.repo = Path(self.temp.name)
        self.root = self.repo / '.agents/skills'
        self.root.mkdir(parents=True)
        self.put('observe/SKILL.md', 'original operational method')
        self.write_json('.agents/skills.lock.json', {
            'skills': {'observe': {}}, 'files': {'observe/SKILL.md': self.digest('original operational method')},
            'release': 'fixture', 'commit': 'fixture',
        })

    @staticmethod
    def digest(text):
        return hashlib.sha256(text.encode()).hexdigest()

    def write_json(self, path, value):
        target = self.repo / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(value))

    def put(self, path, content):
        target = self.root / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content)

    def own(self, path, content):
        self.put(path, content)
        self.write_json('.lighthouse/upgrade.json', {'files': {
            '.agents/skills/' + path: {'hash': self.digest(content)},
        }})

    def verify(self):
        with contextlib.redirect_stdout(io.StringIO()):
            MODULE.verify(self.repo)

    def test_exact_operational_catalog_without_lighthouse(self):
        self.verify()

    def test_owned_engineering_method_can_coexist(self):
        self.own('lighthouse-init/SKILL.md', 'engineering method')
        self.verify()

    def test_changed_engineering_method_is_rejected(self):
        self.own('lighthouse-init/SKILL.md', 'engineering method')
        self.put('lighthouse-init/SKILL.md', 'tampered method')
        with self.assertRaises(ValueError):
            self.verify()

    def test_unrecorded_file_under_engineering_directory_is_rejected(self):
        self.own('lighthouse-init/SKILL.md', 'engineering method')
        self.put('lighthouse-init/extra.md', 'unowned method')
        with self.assertRaises(ValueError):
            self.verify()

    def test_lighthouse_cannot_override_operational_pin(self):
        self.own('observe/SKILL.md', 'different operational method')
        with self.assertRaises(ValueError):
            self.verify()

    def test_ownership_does_not_allow_arbitrary_skill(self):
        self.own('unreviewed/SKILL.md', 'new operational method')
        with self.assertRaises(ValueError):
            self.verify()

    def test_symlink_is_rejected(self):
        (self.root / 'lighthouse-link').symlink_to(self.root / 'observe', target_is_directory=True)
        with self.assertRaises(ValueError):
            self.verify()
