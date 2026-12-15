"""Gateway OAuth renewal and fail-closed private credential storage, with owned HA only."""
import datetime as dt
import json
import os
import unittest
import uuid

import test_home_assistant as owned_ha


class OAuthCredentials(unittest.TestCase):
    def setUp(self):
        self.owned = owned_ha.HomeAssistantReads()
        self.owned.setUp()
        self.addCleanup(self.owned.doCleanups)
        self.connection = self.owned.config['homeAssistant']['node-home']
        self.private = self.owned.f.dir / 'private-oauth'
        self.private.mkdir(mode=0o700)
        self.tokens = self.private / 'tokens.json'
        now = dt.datetime.now(dt.timezone.utc)
        self.data = dict(node='node-home', endpoint=self.connection['endpoint'], clientId='http://127.0.0.1:17648/',
                         entityIds=self.connection['entityIds'], expiresAt=(now + dt.timedelta(days=30)).isoformat(),
                         accessExpiresAt=(now - dt.timedelta(minutes=1)).isoformat(),
                         accessToken='synthetic-expired-access', refreshToken='synthetic-refresh-token')
        self.save()
        self.connection.update(tokenEnvironment=None, credentialFile=str(self.tokens))
        self.owned.start_gateway()
        status, raw = owned_ha.uds(self.owned.f.socket, '/runs', dict(eventId='oauth-' + uuid.uuid4().hex))
        self.assertEqual(200, status)
        self.owned.ticket = json.loads(raw)

    def save(self):
        self.tokens.write_text(json.dumps(self.data))
        self.tokens.chmod(0o600)

    def read(self):
        owned_ha.uds(self.owned.f.socket, '/runs/' + self.owned.ticket['executionId'] + '/close', {})
        status, raw = owned_ha.uds(self.owned.f.socket, '/runs', dict(eventId='oauth-read-' + uuid.uuid4().hex))
        self.assertEqual(200, status)
        self.owned.ticket = json.loads(raw)
        return self.owned.call('homeassistant.state.read', dict(entityId='sensor.room_temperature'))['data']

    def test_expired_access_refreshes_once_and_preserves_original_refresh(self):
        self.assertEqual('available', self.read()['status'])
        self.assertEqual(['/auth/token', '/api/states/sensor.room_temperature'], self.owned.source.calls)
        stored = json.loads(self.tokens.read_text())
        self.assertEqual('synthetic-ha-token', stored['accessToken'])
        self.assertEqual(self.data['refreshToken'], stored['refreshToken'])
        self.assertEqual(0o600, self.tokens.stat().st_mode & 0o777)
        self.assertEqual('available', self.read()['status'])
        self.assertEqual(1, self.owned.source.calls.count('/auth/token'))
        # A local withdrawal is effective on the next invocation; no in-memory token cache.
        self.tokens.unlink()
        self.assertEqual('unavailable', self.read()['status'])
        self.assertEqual(3, len(self.owned.source.calls))

    def test_revoked_refresh_never_calls_state_and_does_not_replace_credentials(self):
        self.owned.source.mode = 'revoked'
        before = self.tokens.read_bytes()
        result = self.read()
        self.assertEqual('unavailable', result['status'])
        self.assertEqual('household-authorization-required', result['reason'])
        self.assertEqual('required', result['authorization'])
        self.assertFalse(result['providerAuthorizationEstablished'])
        self.assertEqual(['/auth/token'], self.owned.source.calls)
        self.assertEqual(before, self.tokens.read_bytes())
        self.assertNotIn('synthetic', json.dumps(result))

    def test_refresh_outage_is_distinct_from_rejected_authorization(self):
        self.owned.source.mode = 'token-unavailable'
        before = self.tokens.read_bytes()
        result = self.read()
        self.assertEqual('household-source-unavailable', result['reason'])
        self.assertNotIn('authorization', result)
        self.assertEqual(['/auth/token'], self.owned.source.calls)
        self.assertEqual(before, self.tokens.read_bytes())

    def test_binding_and_permissions_fail_before_source_access(self):
        for field, value in (('node', 'node-elsewhere'), ('endpoint', 'http://127.0.0.2/'),
                             ('entityIds', ['sensor.elsewhere']), ('expiresAt', '2020-01-01T00:00:00Z')):
            original = self.data.copy()
            self.data[field] = value
            self.save()
            self.assertEqual('unavailable', self.read()['status'])
            self.data = original
        self.save()
        self.tokens.chmod(0o644)
        self.assertEqual('unavailable', self.read()['status'])
        self.tokens.chmod(0o600)
        self.private.chmod(0o755)
        self.assertEqual('unavailable', self.read()['status'])
        self.private.chmod(0o700)
        actual = self.private / 'actual.json'
        self.tokens.rename(actual)
        os.symlink(actual, self.tokens)
        self.assertEqual('unavailable', self.read()['status'])
        self.assertEqual([], self.owned.source.calls)

    def test_invalid_token_response_is_not_persisted(self):
        self.owned.source.mode = 'bad-token-response'
        before = self.tokens.read_bytes()
        self.assertEqual('unavailable', self.read()['status'])
        self.assertEqual(before, self.tokens.read_bytes())
        self.assertEqual(['/auth/token'], self.owned.source.calls)
