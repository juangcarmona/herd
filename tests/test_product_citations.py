"""Exercise strict citation policy against the installed ProductShape provider."""
import re
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class ProductCitationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        for name in ('docs/product', '.product', 'openspec'):
            shutil.copytree(ROOT / name, self.root / name)
        self.proposal = self.root / 'openspec/changes/living-product-foundation/proposal.md'

    def verify(self, strict=True):
        command = (['python3', str(ROOT / 'run/verify_product_citations.py')]
                   if strict else [str(ROOT / 'node_modules/.bin/prodshape'),
                                   'citations', 'verify', '--provider', 'openspec'])
        return subprocess.run(command + ['--root', str(self.root)],
                              capture_output=True, text=True, check=False,
                              env={**os.environ, 'PATH': str(ROOT / 'node_modules/.bin') + os.pathsep + os.environ['PATH']})

    def test_current_citations_allow_unrelated_model_warnings(self):
        result = self.verify()
        self.assertEqual(0, result.returncode, result.stdout + result.stderr)

    def test_stale_digest_fails_even_when_provider_exits_zero(self):
        text = self.proposal.read_text()
        text, count = re.subn(r'sha256:[a-f0-9]{64}', 'sha256:' + '0' * 64, text, count=1)
        self.assertEqual(1, count)
        self.proposal.write_text(text)
        self.assertEqual(0, self.verify(strict=False).returncode)
        result = self.verify()
        self.assertNotEqual(0, result.returncode)
        self.assertIn('must be classified and current', result.stderr)

    def test_unknown_product_reference_fails(self):
        self.proposal.write_text(self.proposal.read_text().replace(
            'CON-INFRASTRUCTURE-INDEPENDENCE', 'CON-NONEXISTENT-REVIEW-FIXTURE'))
        self.assertNotEqual(0, self.verify().returncode)

    def test_unclassified_document_fails(self):
        self.proposal.write_text('# Proposal without product grounding\n')
        self.assertNotEqual(0, self.verify().returncode)
