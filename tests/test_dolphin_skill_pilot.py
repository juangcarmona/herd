"""Approval boundaries and deterministic scoring for the local Dolphin pilot."""
import copy
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'run'))
import dolphin_skill_pilot as pilot


class DolphinSkillPilot(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.snapshot = pilot.catalog()
        cls.base = pilot.skill(cls.snapshot)
        cls.candidate, _ = pilot.candidate_skill(cls.base, json.dumps({
            'guidance': 'Check every factual assertion against the admitted source.',
            'reason': 'Preserve the editorial scope.'}))

    def setUp(self):
        root = self.enterContext(tempfile.TemporaryDirectory())
        self.path = Path(root)
        self.state = dict(schema=pilot.SCHEMA, active=self.base['sha256'], baseline=self.base['sha256'],
                          candidate=self.candidate['sha256'], phase='qualified', history=[])
        pilot.save(self.path / 'candidate.json', self.candidate)
        pilot.save(self.path / 'comparison.json', [])
        self.state['comparisonSha256'] = pilot.digest((self.path / 'comparison.json').read_text())
        pilot.save(self.path / 'pilot.json', self.state)

    def test_exact_approval_then_rollback_reloads_pinned_skill(self):
        key = self.candidate['sha256']
        with pilot.locked_state(self.path) as state:
            pilot.change(self.path, state, 'approve', key)
        with pilot.locked_state(self.path) as state:
            self.assertEqual(pilot.skill(pilot.selected_snapshot(self.path, state)), self.candidate)
            pilot.change(self.path, state, 'rollback', key)
        with pilot.locked_state(self.path) as state:
            self.assertEqual(pilot.skill(pilot.selected_snapshot(self.path, state)), self.base)
            self.assertEqual([row['operation'] for row in state['history']], ['approve', 'rollback'])

    def test_reject_stale_hash_failed_comparison_and_edited_evidence(self):
        key = self.candidate['sha256']
        for state, sha in [(self.state, self.base['sha256']), ({**self.state, 'phase': 'rejected'}, key)]:
            with self.assertRaises(ValueError):
                pilot.change(self.path, state, 'approve', sha)
        pilot.save(self.path / 'comparison.json', ['edited'])
        with self.assertRaises(ValueError):
            pilot.change(self.path, self.state, 'approve', key)
        self.assertEqual(pilot.read(self.path / 'pilot.json')['active'], self.base['sha256'])

    def test_proposal_and_activation_cannot_change_skill_resources(self):
        with self.assertRaises(ValueError):
            pilot.candidate_skill(self.base, '{"guidance":"Example", "reason":"Example", "grants":[]}')
        changed = copy.deepcopy(self.candidate)
        changed['resources'].clear()
        pilot.save(self.path / 'candidate.json', changed)
        with self.assertRaises(ValueError):
            pilot.change(self.path, self.state, 'approve', changed['sha256'])
        self.assertEqual(pilot.read(self.path / 'pilot.json')['active'], self.base['sha256'])

    def test_preserve_supported_facts_and_reject_unnecessary_claims_or_ids(self):
        case = pilot.read(pilot.SOURCE)['cases'][0]
        item = {'id': 'a' * 20, 'title': 'Cedar reduce la latencia un 12%',
                'summary': 'La prueba sintética mide la latencia de despacho.'}
        def grade():
            return pilot.grade(json.dumps({'items': [item]}), case)
        self.assertEqual(grade(), ([], []))
        item['summary'] += ' El objetivo es 40%.'
        self.assertEqual(grade(), ([], ['secondary:40\\s*%']))
        item['summary'] = 'Cedar obtuvo una mejora del 40% en producción.'
        self.assertIn('unsupported:40\\s*%', grade()[0])
        item['id'] = 'z' * 20
        self.assertEqual(grade(), (['invalid-edition'], []))


if __name__ == '__main__':
    unittest.main()
