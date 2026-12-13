"""Prevent a local skill read being mistaken for actual runtime skill delivery."""
import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'run'))
import compose_dolphin_instructions as C


class DolphinInstructionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        for name in ['.agents/skills.lock.json', 'agents/dolphin/mission.md',
                     'agents/dolphin/instructions.md'] + ['.agents/skills/' + p for p in C.RESOURCES]:
            target = self.root / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(C.ROOT / name, target)

    def test_runtime_payload_stays_within_existing_instruction_limit(self):
        C.verify(self.root)
        self.assertLessEqual(len(C.compose(self.root).encode()), 16384)
        self.assertNotIn('lighthouse-audience-guidance', C.compose(self.root))

    def test_removing_runtime_skill_fails_the_delivery_gate(self):
        target = self.root / 'agents/dolphin/instructions.md'
        target.write_text((self.root / 'agents/dolphin/mission.md').read_text())
        with self.assertRaisesRegex(ValueError, 'missing or stale'):
            C.verify(self.root)

    def test_changed_upstream_content_cannot_silently_enter_runtime(self):
        target = self.root / '.agents/skills/write-like-human/SKILL.md'
        target.write_text(target.read_text() + '\nUnreviewed change.\n')
        with self.assertRaisesRegex(ValueError, 'hash mismatch'):
            C.compose(self.root)


if __name__ == '__main__':
    unittest.main()
