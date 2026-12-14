"""Private credential staging verifies one scoped read without runtime activation."""
import http.server
import hashlib
import json
from pathlib import Path
import stat
import sys
import tempfile
import threading
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'run'))
from provision_home_assistant import stage


class Source(http.server.BaseHTTPRequestHandler):
    def log_message(self, *_):
        pass

    def do_GET(self):
        self.server.requests.append(self.path)
        if self.server.redirect:
            self.send_response(302)
            self.send_header('Location', f'http://127.0.0.1:{self.server.server_port}/trap')
            self.end_headers()
            return
        valid = self.headers.get('Authorization') == 'Bearer synthetic-ha-token'
        raw = json.dumps(dict(entity_id='sensor.fixture', state='21.4')).encode()
        self.send_response(200 if valid else 401)
        self.send_header('Content-Length', str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)


class PrivateProvisioning(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.source = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Source)
        self.source.requests, self.source.redirect = [], False
        self.addCleanup(self.source.server_close)
        self.addCleanup(self.source.shutdown)
        threading.Thread(target=self.source.serve_forever, daemon=True).start()
        self.connection = dict(endpoint=f'http://127.0.0.1:{self.source.server_port}/',
                               tokenEnvironment='HERD_TEST_HA_TOKEN', entityIds=['sensor.fixture'])
        self.runtime = self.root / 'runtime.json'
        self.target = self.root / 'private'
        self.save()

    def save(self):
        self.runtime.write_text(json.dumps(dict(homeAssistant={'node-home': self.connection})))

    def test_scoped_read_and_private_files_without_activation(self):
        before = self.runtime.read_bytes()
        stage(self.runtime, 'node-home', self.target, 'synthetic-ha-token')
        self.assertEqual(['/api/states/sensor.fixture'], self.source.requests)
        self.assertEqual(0o700, stat.S_IMODE(self.target.stat().st_mode))
        for path in self.target.iterdir():
            self.assertEqual(0o600, stat.S_IMODE(path.stat().st_mode))
        receipt = json.loads((self.target / 'receipt.json').read_text())
        self.assertFalse(receipt['activated'])
        self.assertFalse(receipt['registryReadVerified'])
        self.assertEqual(hashlib.sha256(before).hexdigest(), receipt['runtimeSha256'])
        self.assertNotIn('synthetic-ha-token', (self.target / 'receipt.json').read_text())
        self.assertEqual(before, self.runtime.read_bytes())
        with self.assertRaises(ValueError):
            stage(self.runtime, 'node-home', self.target, 'different-synthetic-token')
        self.assertIn('synthetic-ha-token', (self.target / 'gateway.env').read_text())

    def test_rejects_git_storage_before_network_or_secret_write(self):
        (self.root / '.git').mkdir()
        with self.assertRaises(ValueError):
            stage(self.runtime, 'node-home', self.target, 'synthetic-ha-token')
        self.assertEqual([], self.source.requests)
        self.assertFalse(self.target.exists())

    def test_redirect_is_not_followed_and_no_credential_is_written(self):
        self.source.redirect = True
        with self.assertRaises(ValueError) as raised:
            stage(self.runtime, 'node-home', self.target, 'synthetic-ha-token')
        self.assertEqual(['/api/states/sensor.fixture'], self.source.requests)
        self.assertNotIn('synthetic-ha-token', str(raised.exception))
        self.assertFalse(self.target.exists())

    def test_invalid_credential_is_not_persisted(self):
        with self.assertRaises(ValueError):
            stage(self.runtime, 'node-home', self.target, 'invalid-synthetic-token')
        self.assertFalse(self.target.exists())

    def test_public_plaintext_and_non_sensor_scope_are_rejected(self):
        for change in (dict(endpoint='http://203.0.113.1/'), dict(entityIds=['light.fixture']),
                       dict(tokenEnvironment='TOKEN\nEVIL=value')):
            with self.subTest(change=change):
                original = self.connection.copy()
                self.connection.update(change)
                self.save()
                with self.assertRaises(ValueError):
                    stage(self.runtime, 'node-home', self.target, 'synthetic-ha-token')
                self.connection = original
        self.assertEqual([], self.source.requests)
        self.assertFalse(self.target.exists())
