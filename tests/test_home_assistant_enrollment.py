"""Mobile browser handoff: one-use state, browser binding, private staging and no activation."""
import http.server
import json
from pathlib import Path
import sys
import tempfile
import threading
import time
import unittest
import urllib.error
import urllib.parse
import urllib.request

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'run'))
from enroll_home_assistant import Enrollment, NoRedirect


class HomeAssistant(http.server.BaseHTTPRequestHandler):
    def log_message(self, *_):
        pass

    def reply(self, value):
        raw = json.dumps(value).encode()
        self.send_response(200)
        self.send_header('Content-Length', str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def do_POST(self):
        fields = urllib.parse.parse_qs(self.rfile.read(int(self.headers['Content-Length'])).decode())
        self.server.calls.append((self.path, fields))
        self.reply(dict(access_token='synthetic-mobile-access', refresh_token='synthetic-mobile-refresh',
                        token_type='Bearer', expires_in=1800))

    def do_GET(self):
        self.server.calls.append((self.path, self.headers.get('Authorization')))
        self.reply(dict(entity_id='sensor.fixture', state='21.4'))


class MobileEnrollment(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.ha = http.server.ThreadingHTTPServer(('127.0.0.1', 0), HomeAssistant)
        self.ha.calls = []
        self.start(self.ha)
        self.receiver = http.server.HTTPServer(('127.0.0.1', 0), http.server.BaseHTTPRequestHandler)
        self.url = f'http://127.0.0.1:{self.receiver.server_port}/'
        self.runtime = self.root / 'runtime.json'
        self.runtime.write_text(json.dumps(dict(homeAssistant={'node-home': dict(
            endpoint=f'http://127.0.0.1:{self.ha.server_port}/', tokenEnvironment='HERD_HA_TOKEN', entityIds=['sensor.fixture'])})))
        self.enrollment = Enrollment(self.runtime, 'node-home', self.root / 'private', self.url)
        self.receiver.RequestHandlerClass = self.enrollment.handler()
        self.start(self.receiver)
        self.opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())

    def start(self, server):
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        threading.Thread(target=server.serve_forever, daemon=True).start()

    def call(self, path, data=None, headers=None):
        request = urllib.request.Request(self.url + path, data=data, headers=headers or {})
        try:
            response = self.opener.open(request, timeout=3)
        except urllib.error.HTTPError as error:
            response = error
        with response:
            return response.status, response.read().decode(), response.headers

    def begin(self):
        status, page, headers = self.call(self.enrollment.entry)
        self.assertEqual(200, status)
        self.assertIn('permissions of your signed-in account', page)
        self.assertEqual('no-store', headers['Cache-Control'])
        self.cookie = headers['Set-Cookie'].split(';')[0]
        payload = urllib.parse.urlencode(dict(state=self.enrollment.state)).encode()
        status, _, headers = self.call('authorize', payload, dict(Cookie=self.cookie, Origin=self.url.rstrip('/')))
        self.assertEqual(303, status)
        location = urllib.parse.urlsplit(headers['Location'])
        fields = urllib.parse.parse_qs(location.query)
        self.assertEqual([self.url + 'callback'], fields['redirect_uri'])
        return 'callback?' + urllib.parse.urlencode(dict(state=self.enrollment.state, code='synthetic-code'))

    def test_mobile_round_trip_stages_private_candidate_without_mutating_runtime(self):
        before = self.runtime.read_bytes()
        callback = self.begin()
        status, page, _ = self.call(callback, headers={'Cookie': self.cookie})
        self.assertEqual(200, status)
        self.assertIn('Authorization received', page)
        self.assertNotIn('synthetic-mobile-access', page)
        self.assertEqual(403, self.call(callback, headers={'Cookie': self.cookie})[0])
        self.assertEqual(2, len(self.ha.calls))
        directory = self.enrollment.directory
        self.assertEqual(0o700, directory.stat().st_mode & 0o777)
        for file in directory.iterdir():
            self.assertEqual(0o600, file.stat().st_mode & 0o777)
        candidate = json.loads((directory / 'runtime.candidate.json').read_text())
        self.assertIsNone(candidate['homeAssistant']['node-home']['tokenEnvironment'])
        self.assertEqual(str(directory / 'tokens.json'), candidate['homeAssistant']['node-home']['credentialFile'])
        receipt = json.loads((directory / 'receipt.json').read_text())
        self.assertFalse(receipt['activated'])
        self.assertTrue(receipt['stateReadVerified'])
        self.assertFalse(receipt['registryReadVerified'])
        self.assertNotIn('synthetic-mobile', json.dumps(receipt))
        self.assertEqual(before, self.runtime.read_bytes())

    def test_wrong_state_or_browser_never_exchanges_code(self):
        callback = self.begin()
        self.assertEqual(403, self.call(callback)[0])
        self.assertEqual(403, self.call(callback.replace(self.enrollment.state, 'wrong'), headers={'Cookie': self.cookie})[0])
        self.assertEqual([], self.ha.calls)
        self.assertFalse(self.enrollment.consumed)

    def test_cross_origin_post_and_wrong_host_are_denied(self):
        self.call(self.enrollment.entry)
        payload = urllib.parse.urlencode(dict(state=self.enrollment.state)).encode()
        self.assertEqual(403, self.call('authorize', payload, dict(Origin='http://evil.invalid', Cookie='herd_ha_enrollment=' + self.enrollment.browser))[0])
        self.assertEqual(403, self.call(self.enrollment.entry, headers={'Host': 'evil.invalid'})[0])
        self.assertEqual([], self.ha.calls)

    def test_expired_window_and_public_callback_are_rejected(self):
        self.enrollment.deadline = time.monotonic() - 1
        self.assertEqual(403, self.call(self.enrollment.entry)[0])
        with self.assertRaises(ValueError):
            Enrollment(self.runtime, 'node-home', self.root / 'public', 'http://203.0.113.1:17648/')
        self.assertFalse((self.root / 'public').exists())
