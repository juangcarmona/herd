"""Private PKCE operator flow: no real account, credentials, data or activation."""
import contextlib
import copy
import datetime as dt
import importlib.util
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('domusmind_access', ROOT/'run/domusmind_access.py')
access = importlib.util.module_from_spec(spec)
spec.loader.exec_module(access)
HOME = '33333333-3333-4333-8333-333333333333'
CHILD = '11111111-1111-4111-8111-111111111111'


class Enrollment(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.directory = Path(self.temp.name)
        with contextlib.redirect_stdout(io.StringIO()):
            access.prepare(self.directory)
        self.runtime = self.directory/'candidate.json'

    def ready(self):
        self.plan = access.private_read(self.directory/'activation-plan.json')
        self.plan.update(gates={g: True for g in access.GATES}, redirectUri='https://herd.example/callback',
                         productDecisionReference='owned-fixture-product-approval', timeZoneDecisionReference='owned-fixture-zone-decision')
        self.c = access.private_read(self.directory/'connection.json')
        self.c.update(issuer='https://domusmind.example/', resource='https://domusmind.example/mcp', householdId=HOME,
                      memberIds=[CHILD], householdTimeZone='Europe/Madrid', timeZoneAuthority='owned-fixture-household-zone')
        self.p = dict(name='shepherd', kind='agent', uid=62104,
                      grants=[dict(capability=cap, node='node-home', resource='children-agenda') for cap in access.CAPABILITIES])
        self.save()

    def save(self):
        access.private_write(self.directory/'activation-plan.json', self.plan)
        access.private_write(self.directory/'connection.json', self.c)
        access.private_write(self.runtime, dict(principals=[self.p], domusMindAgenda=dict(shepherd=self.c)))

    def begun(self):
        self.ready()
        with patch.object(access, 'preflight'), contextlib.redirect_stdout(io.StringIO()):
            access.begin(self.directory, self.runtime)
        pending = access.private_read(self.directory/'pending.json')
        self.callback = self.directory/'callback.json'
        self.grant = self.directory/'grant.json'
        access.private_write(self.callback, dict(callbackUrl=self.plan['redirectUri']+'?code=owned-fixture-code&state='+pending['state']))
        access.private_write(self.grant, dict(authorizationId='owned-fixture-grant', integrationName='shepherd', householdId=HOME,
                             memberIds=[CHILD], scopes=['mcp.agenda.read'], expiresAtUtc=(access.now()+dt.timedelta(days=1)).isoformat()))
        return pending

    def test_prepare_is_private_inactive_and_does_not_replace_configuration(self):
        for p in self.directory.iterdir():
            self.assertEqual(0o600, p.stat().st_mode & 0o777)
        self.assertFalse((self.directory/'tokens.json').exists())
        self.assertFalse(access.private_read(self.directory/'activation-plan.json')['activated'])
        with self.assertRaises(ValueError):
            access.prepare(self.directory)

    def test_incomplete_gate_stops_before_transport(self):
        with patch.object(access, 'request_json') as request:
            with self.assertRaises(ValueError):
                access.connection(self.directory, self.runtime)
            request.assert_not_called()

    def test_enrollment_cannot_store_secrets_in_git_or_overwrite_another_private_file(self):
        self.ready()
        self.c['credentialFile'] = str(self.directory/'candidate.json')
        self.save()
        with self.assertRaises(ValueError):
            access.connection(self.directory, self.runtime)
        (self.directory/'.git').mkdir()
        with self.assertRaises(ValueError):
            access.private_read(self.directory/'connection.json')

    def test_no_human_password_or_wrong_policy_fallback(self):
        self.ready()
        self.p['grants'][0]['resource'] = 'another-agenda'
        self.save()
        with self.assertRaises(ValueError):
            access.connection(self.directory, self.runtime)
        self.assertFalse((self.directory/'tokens.json').exists())

    def test_discovery_rejects_wrong_issuer_resource_and_endpoint(self):
        self.ready()
        metadata = dict(issuer=self.c['issuer'], authorization_endpoint=self.c['issuer']+'oauth/authorize', token_endpoint=self.c['issuer']+'oauth/token',
                        scopes_supported=['mcp.agenda.read'], code_challenge_methods_supported=['S256'])
        resource = dict(resource=self.c['resource'], authorization_servers=[self.c['issuer']])
        with patch.object(access, 'request_json', side_effect=[metadata,resource]):
            access.preflight(self.c)
        for key in ('issuer', 'token_endpoint'):
            wrong = {**metadata, key:'https://unexpected.example/'}
            with patch.object(access, 'request_json', side_effect=[wrong,resource]), self.assertRaises(ValueError):
                access.preflight(self.c)
        with patch.object(access, 'request_json', side_effect=[metadata,{**resource, 'resource':'https://unexpected.example/mcp'}]), self.assertRaises(ValueError):
            access.preflight(self.c)

    def test_state_and_adult_exported_grant_binding_are_required(self):
        self.begun()
        access.private_write(self.callback, dict(callbackUrl=self.plan['redirectUri']+'?code=owned-fixture-code&state=wrong'))
        with patch.object(access, 'request_json') as request, self.assertRaises(ValueError):
            access.finish(self.directory, self.runtime, self.callback, self.grant)
        request.assert_not_called()
        self.assertFalse((self.directory/'tokens.json').exists())

    def test_member_scope_and_expiry_reject_before_token_exchange(self):
        pending = self.begun()
        grant = access.private_read(self.grant)
        grant['memberIds'] = [HOME]
        access.private_write(self.grant, grant)
        with patch.object(access, 'request_json') as request, self.assertRaises(ValueError):
            access.finish(self.directory, self.runtime, self.callback, self.grant)
        request.assert_not_called()
        pending['expiresAt'] = (access.now()-dt.timedelta(seconds=1)).isoformat()
        access.private_write(self.directory/'pending.json', pending)
        with self.assertRaises(ValueError):
            access.finish(self.directory, self.runtime, self.callback, self.grant)

    def test_exchange_persists_only_bound_private_read_scope_and_consumes_state(self):
        self.begun()
        token = dict(token_type='Bearer', scope='mcp.agenda.read offline_access', expires_in=300,
                     access_token='owned-fixture-access', refresh_token='owned-fixture-refresh')
        output = io.StringIO()
        with patch.object(access, 'request_json', return_value=token) as request, contextlib.redirect_stdout(output):
            access.finish(self.directory, self.runtime, self.callback, self.grant)
        saved = access.private_read(self.directory/'tokens.json')
        self.assertEqual('shepherd', saved['principal'])
        self.assertEqual([CHILD], saved['memberIds'])
        self.assertNotIn(token['access_token'], output.getvalue())
        self.assertEqual(self.c['resource'], request.call_args[0][1]['resource'])
        self.assertIn('code_verifier', request.call_args[0][1])
        self.assertFalse((self.directory/'pending.json').exists())

    def test_excess_write_scope_never_creates_credentials(self):
        self.begun()
        with patch.object(access, 'request_json', return_value=dict(token_type='Bearer', scope='mcp.agenda.read mcp.write', expires_in=300)), self.assertRaises(ValueError):
            access.finish(self.directory, self.runtime, self.callback, self.grant)
        self.assertFalse((self.directory/'tokens.json').exists())
