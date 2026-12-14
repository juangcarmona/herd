"""Operator callback qualification; all grant data and TLS endpoints are fixtures."""
import contextlib
import datetime as dt
import io
import json
from pathlib import Path
import socket
import ssl
import subprocess
import sys
import tempfile
import threading
import time
import unittest
import urllib.error
import urllib.parse
import urllib.request
from unittest.mock import patch

RUN = Path(__file__).resolve().parents[1]/'run'
sys.path.insert(0, str(RUN))
import domusmind_enroll as enroll
access = enroll.access


class Callback(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.directory = Path(self.temp.name)
        with contextlib.redirect_stdout(io.StringIO()):
            access.prepare(self.directory)
        with socket.socket() as sock:
            sock.bind(('127.0.0.1', 0))
            self.port = sock.getsockname()[1]
        self.plan = dict(activated=False, gates={g: True for g in access.GATES},
            redirectUri=f'https://127.0.0.1:{self.port}/domusmind/callback',
            privateCidrs=['127.0.0.0/8'], expectedHouseholdTimeZone='Europe/Madrid',
            productDecisionReference='owned-pilot-approval', timeZoneDecisionReference='owned-zone-approval')
        self.connection = access.private_read(self.directory/'connection.json')
        self.connection.update(issuer='https://127.0.0.1/', resource='https://127.0.0.1/mcp')
        self.runtime_path = self.directory/'runtime.json'
        self.runtime = dict(principals=[dict(name='shepherd', kind='agent', uid=62104,
                            grants=[dict(capability='existing.read', node='node-home', resource='old')])], unrelated='preserved')
        self.save()
        self.grant = dict(authorizationId='fixture-grant', integrationName='shepherd',
            householdId='33333333-3333-4333-8333-333333333333', memberIds=['11111111-1111-4111-8111-111111111111'],
            scopes=['mcp.agenda.read'], expiresAtUtc=(access.now()+dt.timedelta(days=1)).isoformat(),
            householdTimeZone='Europe/Madrid', timeZoneAuthority=enroll.AUTHORITY)
        self.token = dict(token_type='Bearer', scope=access.SCOPE, expires_in=300,
                          access_token='owned-test-token', refresh_token='owned-test-refresh')

    def save(self):
        access.private_write(self.directory/'activation-plan.json', self.plan)
        access.private_write(self.directory/'connection.json', self.connection)
        access.private_write(self.runtime_path, self.runtime)

    def test_bootstrap_does_not_need_preconsent_family_identifiers_or_claim_a_zone(self):
        self.plan['gates']['householdTimeZoneEstablished'] = False
        self.save()
        with patch.object(access, 'preflight'):
            enroll.binding(self.directory, self.runtime_path)
        self.assertFalse((self.directory/'tokens.json').exists())

    def test_binding_rejects_public_listener_and_missing_real_prerequisites(self):
        for change in (dict(redirectUri='https://8.8.8.8:443/domusmind/callback'),
                       dict(privateCidrs=['0.0.0.0/0']), dict(productDecisionReference=None)):
            access.private_write(self.directory/'activation-plan.json', dict(self.plan, **change))
            with patch.object(access, 'preflight') as preflight:
                with self.assertRaises(ValueError):
                    enroll.binding(self.directory, self.runtime_path)
                preflight.assert_not_called()

    def test_scope_child_expiry_and_official_zone_are_source_checked(self):
        for key, value in [('integrationName', 'other'), ('scopes', ['mcp.read']),
                           ('memberIds', []), ('memberIds', self.grant['memberIds']*2),
                           ('householdTimeZone', 'Europe/London'), ('timeZoneAuthority', 'host'),
                           ('expiresAtUtc', (access.now()-dt.timedelta(seconds=1)).isoformat())]:
            with self.subTest(key=key, value=value), self.assertRaises(ValueError):
                enroll.validate_grant(dict(self.grant, **{key: value}), self.token, 'Europe/Madrid')
        with self.assertRaises(ValueError):
            enroll.validate_grant(self.grant, dict(self.token, scope='mcp.agenda.read mcp.write offline_access'), 'Europe/Madrid')

    def test_valid_completion_stages_private_candidate_and_preserves_live_config(self):
        original = self.runtime_path.read_bytes()
        with patch.object(access, 'request_json', side_effect=[self.token, self.grant]) as request:
            enroll.complete(self.directory, self.plan, self.connection, self.runtime['principals'][0], self.runtime, 'fixture-verifier', 'fixture-code')
        self.assertEqual(original, self.runtime_path.read_bytes())
        self.assertEqual('preserved', access.private_read(self.directory/'runtime-candidate.json')['unrelated'])
        self.assertEqual('Bearer owned-test-token', request.call_args.kwargs['headers']['Authorization'])
        candidate = access.private_read(self.directory/'runtime-candidate.json')
        self.assertEqual(3, len(candidate['principals'][0]['grants']))
        self.assertNotIn('owned-test-token', json.dumps(candidate))
        self.assertFalse(access.private_read(self.directory/'enrollment-receipt.json')['activated'])
        for path in self.directory.iterdir():
            self.assertEqual(0o600, path.stat().st_mode & 0o777)

    def test_bad_grant_never_writes_credentials(self):
        with patch.object(access, 'request_json', side_effect=[self.token, dict(self.grant, scopes=['mcp.write'])]):
            with self.assertRaises(ValueError):
                enroll.complete(self.directory, self.plan, self.connection, self.runtime['principals'][0], self.runtime, 'fixture-verifier', 'fixture-code')
        self.assertFalse((self.directory/'tokens.json').exists())

    def test_real_https_callback_validates_state_consumes_once_and_does_not_log_code(self):
        certificate, key = self.directory/'tls.crt', self.directory/'tls.key'
        subprocess.run(['openssl', 'req', '-x509', '-newkey', 'rsa:2048', '-nodes', '-days', '1',
            '-keyout', str(key), '-out', str(certificate), '-subj', '/CN=Owned callback fixture',
            '-addext', 'subjectAltName=IP:127.0.0.1'], check=True, capture_output=True)
        certificate.chmod(0o600)
        key.chmod(0o600)
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}),
            urllib.request.HTTPSHandler(context=ssl.create_default_context(cafile=str(certificate))))
        result, output = [], io.StringIO()
        def run():
            result.append(enroll.serve(self.directory, self.runtime_path, certificate, key, lifetime=5))
        with patch.object(access, 'preflight'), patch.object(enroll, 'complete') as complete, contextlib.redirect_stdout(output):
            thread = threading.Thread(target=run)
            thread.start()
            try:
                start = f'https://127.0.0.1:{self.port}/start'
                for _ in range(50):
                    try:
                        with opener.open(start, timeout=1) as response:
                            body = response.read().decode()
                        break
                    except urllib.error.URLError:
                        time.sleep(.02)
                else:
                    self.fail('Callback fixture failed to bind.')
                import html
                query = urllib.parse.parse_qs(urllib.parse.urlsplit(html.unescape(body.split('href="')[1].split('"')[0])).query)
                callback = self.plan['redirectUri']+'?code=PRIVATE_FIXTURE_CODE&state='
                with self.assertRaises(urllib.error.HTTPError) as rejected:
                    opener.open(callback+'wrong-state', timeout=1)
                self.assertEqual(400, rejected.exception.code)
                rejected.exception.close()
                complete.assert_not_called()
                with opener.open(callback+query['state'][0], timeout=1) as response:
                    self.assertEqual(200, response.status)
                thread.join(6)
                self.assertFalse(thread.is_alive())
                complete.assert_called_once()
                self.assertEqual([True], result)
                self.assertNotIn('PRIVATE_FIXTURE_CODE', output.getvalue())
                self.assertTrue(access.private_read(self.directory/'enrollment-attempt.json')['callbackConsumed'])
            finally:
                thread.join(6)


if __name__ == '__main__':
    unittest.main()
