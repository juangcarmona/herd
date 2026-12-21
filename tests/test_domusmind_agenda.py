"""Owned HTTPS MCP/OAuth fixtures through the real authenticated Herd gateway and isolated MAF."""
import datetime as dt
import http.server
import json
import os
from pathlib import Path
import ssl
import sys
import subprocess
import threading
import time
import unittest
import urllib.parse
import uuid

from test_process_integration import Fixture, ROOT, DOTNET, uds

CHILD = '11111111-1111-4111-8111-111111111111'
OTHER = '22222222-2222-4222-8222-222222222222'
HOME = '33333333-3333-4333-8333-333333333333'


class OwnedTlsServer(http.server.ThreadingHTTPServer):
    def handle_error(self, request, client_address):
        if not isinstance(sys.exception(), (BrokenPipeError, ConnectionResetError, ssl.SSLError)):
            super().handle_error(request, client_address)


def instant(seconds):
    return (dt.datetime.now(dt.timezone.utc) + dt.timedelta(seconds=seconds)).isoformat()


class McpSource(http.server.BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'

    def log_message(self, *_):
        pass

    def reply(self, body, status=200):
        raw = json.dumps(body).encode() if body is not None else b''
        self.send_response(status)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def read_body(self):
        if self.headers.get('Transfer-Encoding', '').lower() == 'chunked':
            body = b''
            while True:
                size = int(self.rfile.readline().strip(), 16)
                if not size:
                    self.rfile.readline()
                    return body
                body += self.rfile.read(size)
                self.rfile.read(2)
        return self.rfile.read(int(self.headers.get('Content-Length', '0')))

    def do_DELETE(self):
        self.server.paths.append(('DELETE', self.path))
        self.reply(None)

    def do_POST(self):
        self.server.paths.append(('POST', self.path))
        body = self.read_body()
        if self.path == '/oauth/token':
            data = urllib.parse.parse_qs(body.decode())
            self.server.refreshes.append(data)
            if self.server.revoked or data.get('refresh_token') != [self.server.refresh]:
                self.reply({'error': 'invalid_grant'}, 400)
                return
            self.server.token, self.server.refresh = 'fixture-access-rotated', 'fixture-refresh-rotated'
            self.reply(dict(access_token=self.server.token, refresh_token=self.server.refresh,
                            token_type='Bearer', scope='mcp.agenda.read offline_access', expires_in=300))
            return
        if self.path != '/mcp':
            self.reply(None, 404)
            return
        if self.server.revoked or self.headers.get('Authorization') != 'Bearer ' + self.server.token:
            self.reply({'error': 'unauthenticated'}, 401)
            return
        if self.server.mode == 'redirect':
            self.send_response(302)
            self.send_header('Location', self.server.issuer + 'trap')
            self.send_header('Content-Length', '0')
            self.end_headers()
            return
        data = json.loads(body)
        self.server.methods.append(data['method'])
        if 'id' not in data:
            self.reply(None, 202)
            return
        result = {}
        if data['method'] == 'server/discover':
            result = dict(supportedVersions=['2026-07-28'], capabilities={'tools': {}}, ttlMs=0, cacheScope='private')
        elif data['method'] == 'initialize':
            result = dict(protocolVersion='2026-07-28', capabilities={'tools': {}},
                          serverInfo=dict(name='Owned MCP fixture', version='1.0'))
        elif data['method'] == 'tools/call':
            params = data['params']
            self.server.calls.append(params)
            result = self.tool_result(params)
        self.reply(dict(jsonrpc='2.0', id=data['id'], result=result))

    def tool_result(self, params):
        if self.server.mode == 'error':
            result = dict(isError=True, structuredContent=dict(code='ACCESS_DENIED', message='SENSITIVE_SOURCE_ERROR'), content=[])
        elif params['name'] == 'household_members_list':
            result = dict(structuredContent=dict(members=[dict(memberId=self.server.child, name='Fixture Child', role='Child')],
                          householdTimeZone=getattr(self.server, 'zone', 'Europe/Madrid'), timeZoneAuthority='domusmind:household-settings'), content=[])
        elif params['name'] == 'agenda_get':
            result = dict(content=[], structuredContent=dict(events=[] if self.server.mode != 'broad' else [{'title': 'FORBIDDEN'}],
                          listItems=[], notes=[], memberAgendas=[dict(memberId=self.server.child, memberName='Fixture Child', events=self.server.events)]))
            if self.server.mode == 'oversized':
                result['structuredContent']['unexpected'] = 'x' * 70000
            if self.server.mode == 'malformed':
                result['structuredContent'] = dict(memberAgendas=[])
        else:
            result = dict(isError=True, structuredContent=dict(code='ACCESS_DENIED'), content=[])
        return result


class AgendaModel(http.server.BaseHTTPRequestHandler):
    def log_message(self, *_):
        pass

    def do_POST(self):
        data = json.loads(self.rfile.read(int(self.headers['Content-Length'])))
        self.server.agenda_requests.append(data)
        n = len(self.server.agenda_requests)
        message = dict(role='assistant', content='HERD_OK: owned agenda fixture received.')
        if n <= 2:
            name = 'ResolveAuthorizedChildren' if n == 1 else 'ReadChildrenAgenda'
            arguments = dict(node='node-home')
            if n == 2:
                arguments['when'] = 'next-tuesday'
            message = dict(role='assistant', content=None, tool_calls=[dict(id=f'fixture-{n}', type='function',
                           function=dict(name=name, arguments=json.dumps(arguments)))])
        raw = json.dumps(dict(id='chatcmpl-fixture', object='chat.completion', model='fixture',
                              choices=[dict(index=0, message=message, finish_reason='tool_calls' if n <= 2 else 'stop')],
                              usage=dict(prompt_tokens=20, completion_tokens=10, total_tokens=30))).encode()
        self.send_response(200)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)


class DomusMindAgendaFixture:
    source_handler = McpSource
    household_zone = "Europe/Madrid"

    def setUp(self):
        self.f = Fixture(identity='shepherd')
        self.addCleanup(self.f.close)
        self.f.process.terminate()
        self.f.process.wait(8)
        self.private = self.f.dir / 'private'
        self.private.mkdir(mode=0o700)
        self.cert, self.key = self.private/'fixture-cert.pem', self.private/'fixture-key.pem'
        subprocess.run(['openssl', 'req', '-x509', '-newkey', 'rsa:2048', '-nodes', '-days', '1',
                        '-subj', '/CN=Owned local fixture', '-addext', 'subjectAltName=IP:127.0.0.1',
                        '-keyout', str(self.key), '-out', str(self.cert)], check=True, capture_output=True)
        self.source = OwnedTlsServer(('127.0.0.1', 0), self.source_handler)
        context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        context.load_cert_chain(self.cert, self.key)
        self.source.socket = context.wrap_socket(self.source.socket, server_side=True)
        self.source.issuer = f'https://127.0.0.1:{self.source.server_port}/'
        self.source.token, self.source.refresh = 'fixture-access-initial', 'fixture-refresh-initial'
        self.source.calls, self.source.paths, self.source.methods, self.source.refreshes = [], [], [], []
        self.source.revoked, self.source.mode, self.source.child = False, 'normal', CHILD
        self.source.zone = self.household_zone
        self.source.events = [dict(title='Owned synthetic activity', startsAtUtc='2026-12-15T08:00:00Z',
                                   endsAtUtc='2026-12-15T09:00:00Z', allDay=False, status='scheduled')]
        threading.Thread(target=self.source.serve_forever, daemon=True).start()
        self.addCleanup(self.source.server_close)
        self.addCleanup(self.source.shutdown)
        self.file = self.private/'tokens.json'
        self.tokens = dict(principal='shepherd', issuer=self.source.issuer, resource=self.source.issuer+'mcp',
                           clientId='domusmind-herd-agent', householdId=HOME, memberIds=[CHILD], integrationName='shepherd',
                           authorizationId='owned-fixture-grant', scope='mcp.agenda.read offline_access',
                           grantExpiresAt=instant(86400), accessExpiresAt=instant(300),
                           accessToken=self.source.token, refreshToken=self.source.refresh)
        self.save_tokens()
        self.path = Path(self.f.env['HERD_RUNTIME_CONFIG'])
        self.config = json.loads(self.path.read_text())
        self.caps = ['domusmind.children.resolve', 'domusmind.agenda.read']
        self.config['principals'][0].update(nodes=['node-home'], grants=[dict(capability=c, node='node-home', resource='children-agenda') for c in self.caps])
        self.connection = dict(node='node-home', issuer=self.source.issuer, resource=self.source.issuer+'mcp',
                               clientId='domusmind-herd-agent', credentialFile=str(self.file), householdId=HOME, memberIds=[CHILD],
                               householdTimeZone=self.household_zone, timeZoneAuthority='domusmind:household-settings')
        self.config['domusMindAgenda'] = dict(shepherd=self.connection)
        self.f.env['SSL_CERT_FILE'] = str(self.cert)
        self.configure_gateway()
        self.restart()

    def configure_gateway(self):
        pass

    def save_tokens(self):
        self.file.write_text(json.dumps(self.tokens))
        self.file.chmod(0o600)

    def restart(self):
        if self.f.process.poll() is None:
            self.f.process.terminate()
            self.f.process.wait(8)
        self.path.write_text(json.dumps(self.config))
        self.f.process = subprocess.Popen([DOTNET, str(ROOT/'src/Herd.ControlPlane/bin/Debug/net10.0/Herd.ControlPlane.dll')],
                                         env=self.f.env, stdout=self.f.log, stderr=subprocess.STDOUT)
        for _ in range(120):
            if self.f.process.poll() is not None:
                self.f.log.seek(0)
                self.fail(self.f.log.read())
            try:
                if uds(self.f.socket, '/health/live')[0] == 200:
                    return
            except OSError:
                pass
            time.sleep(.05)
        self.fail('Owned gateway startup timed out')

    def call(self, cap=None, arguments=None, request=None):
        status, body = uds(self.f.socket, '/runs', dict(eventId='fixture-'+uuid.uuid4().hex))
        self.assertEqual(200, status, body)
        run = json.loads(body)
        payload = dict(executionId=run['executionId'], capability=cap or self.caps[0], node='node-home', resource='children-agenda',
                       arguments=arguments or {}, correlationId='fixture-correlation', idempotencyKey='fixture-'+uuid.uuid4().hex,
                       deadline=run['deadline'], evidence=[])
        payload.update(request or {})
        try:
            status, body = uds(self.f.socket, '/capabilities', payload)
        finally:
            uds(self.f.socket, '/runs/'+run['executionId']+'/close', {})
        self.assertEqual(200, status, body)
        self.last = payload
        return json.loads(body)


class DomusMindAgenda(DomusMindAgendaFixture, unittest.TestCase):
    def test_scoped_directory_and_no_secret_or_family_payload_persistence(self):
        result = self.call()
        self.assertEqual('Executed', result['status'], result)
        self.assertEqual(CHILD, result['data']['members'][0]['memberId'])
        stored = (self.f.dir/'control'/'receipts.json').read_text() + (self.f.dir/'control'/'audit.jsonl').read_text()
        for forbidden in ('Fixture Child', self.source.token, self.source.refresh, CHILD):
            self.assertNotIn(forbidden, stored)

    def test_household_local_day_and_cross_midnight_filter(self):
        day = '2026-12-15'
        # Deliberately include rows outside the local day in the upstream response.
        self.source.events += [
            dict(title='Previous local day', startsAtUtc='2026-12-14T22:59:59Z',
                 endsAtUtc=None, allDay=False, status='scheduled'),
            dict(title='Local midnight', startsAtUtc='2026-12-14T23:00:00Z',
                 endsAtUtc=None, allDay=False, status='scheduled'),
            dict(title='Following local day', startsAtUtc='2026-12-15T23:00:00Z',
                 endsAtUtc=None, allDay=False, status='scheduled'),
        ]
        result = self.call(self.caps[1], dict(when=day))
        self.assertEqual('Executed', result['status'], result)
        self.assertEqual(day, result['data']['date'])
        self.assertEqual('Europe/Madrid', result['data']['timeZone'])
        events = result['data']['members'][0]['events']
        self.assertEqual(['Local midnight', 'Owned synthetic activity'], [e['title'] for e in events])
        self.assertEqual(day + 'T00:00:00+01:00', events[0]['startsAt'])
        self.assertEqual({'from': day, 'to': day}, self.source.calls[-1]['arguments'])

    def test_local_days_include_midnight_dst_gap_and_both_fold_occurrences(self):
        cases = [
            ('America/Santiago', '2026-09-06', '2026-09-06T04:00:00Z', '2026-09-07T03:00:00Z'),
            ('America/Santiago', '2026-09-05', '2026-09-05T04:00:00Z', '2026-09-06T04:00:00Z'),
            ('America/Havana', '2026-11-01', '2026-11-01T04:00:00Z', '2026-11-02T05:00:00Z'),
            ('Pacific/Apia', '2011-12-29', '2011-12-29T10:00:00Z', '2011-12-30T10:00:00Z'),
        ]
        for zone, day, start, end in cases:
            with self.subTest(zone=zone, day=day):
                self.connection['householdTimeZone'] = self.source.zone = zone
                self.restart()
                first = dt.datetime.fromisoformat(start)
                self.source.events = [
                    dict(title=title, startsAtUtc=when, endsAtUtc=None, allDay=False, status='scheduled')
                    for title, when in [
                        ('Before day', (first-dt.timedelta(seconds=1)).isoformat().replace('+00:00', 'Z')),
                        ('First instant', start),
                        ('One hour later', (first+dt.timedelta(hours=1)).isoformat().replace('+00:00', 'Z')),
                        ('Following day', end),
                    ]
                ]
                result = self.call(self.caps[1], dict(when=day))
                self.assertEqual('Executed', result['status'], result)
                events = result['data']['members'][0]['events']
                self.assertEqual(['First instant', 'One hour later'], [e['title'] for e in events])
                self.assertEqual(day, events[0]['startsAt'][:10])
                self.assertEqual({'from': day, 'to': day}, self.source.calls[-1]['arguments'])

    def test_skipped_local_date_is_a_failure_without_agenda_payload(self):
        self.connection['householdTimeZone'] = self.source.zone = 'Pacific/Apia'
        self.restart()
        result = self.call(self.caps[1], dict(when='2011-12-30'))
        self.assertEqual('PreconditionFailed', result['status'], result)
        self.assertIsNone(result.get('data'))
        self.assertFalse(any(c['name'] == 'agenda_get' for c in self.source.calls))

    def test_empty_is_success_and_revocation_cuts_next_request(self):
        self.source.events = []
        self.assertEqual('empty', self.call(self.caps[1], dict(when='2026-12-15'))['data']['status'])
        self.source.revoked = True
        denied = self.call(self.caps[1], dict(when='2026-12-15'))
        self.assertEqual('Denied', denied['status'], denied)
        self.assertIsNone(denied.get('data'))

    def test_replay_never_returns_old_family_evidence(self):
        result = self.call(self.caps[1], dict(when='2026-12-15'))
        self.assertEqual('Executed', result['status'], result)
        self.assertEqual('ok', result['data']['status'])
        self.source.revoked = True
        result = json.loads(uds(self.f.socket, '/capabilities', self.last)[1])
        self.assertEqual('fresh-domusmind-authorization-required', result['code'])
        self.assertIsNone(result.get('data'))

    def test_wrong_household_or_principal_binding_fails_before_network(self):
        for key, value in [('householdId', OTHER), ('principal', 'hawk'), ('integrationName', 'other-agent')]:
            previous = self.tokens[key]
            self.tokens[key] = value
            self.save_tokens()
            self.assertEqual('Denied', self.call()['status'])
            self.tokens[key] = previous
        self.assertEqual([], self.source.paths)

    def test_unselected_member_or_broad_response_is_denied(self):
        self.source.child = OTHER
        self.assertEqual('Denied', self.call()['status'])
        self.source.child, self.source.mode = CHILD, 'broad'
        self.assertEqual('Denied', self.call(self.caps[1], dict(when='2026-12-15'))['status'])

    def test_expired_grant_and_excess_scopes_fail_without_network(self):
        self.tokens['grantExpiresAt'] = instant(-1)
        self.save_tokens()
        self.assertEqual('domusmind-grant-expired', self.call()['code'])
        self.tokens.update(grantExpiresAt=instant(300), scope='mcp.agenda.read mcp.write')
        self.save_tokens()
        self.assertEqual('Denied', self.call()['status'])
        self.assertEqual([], self.source.paths)

    def test_refresh_rotates_and_persists_private_tokens(self):
        self.tokens['accessExpiresAt'] = instant(-1)
        self.save_tokens()
        result = self.call()
        self.assertEqual('Executed', result['status'], result)
        saved = json.loads(self.file.read_text())
        self.assertEqual(self.source.refresh, saved['refreshToken'])
        self.assertEqual(0o600, self.file.stat().st_mode & 0o777)
        self.assertEqual(1, len(self.source.refreshes))
        self.assertEqual([self.connection['resource']], self.source.refreshes[0]['resource'])
        self.assertEqual('Executed', self.call()['status'])
        self.assertEqual(1, len(self.source.refreshes))

    def test_revoked_refresh_is_denied(self):
        self.tokens['accessExpiresAt'] = instant(-1)
        self.save_tokens()
        self.source.revoked = True
        result = self.call()
        self.assertEqual('domusmind-refresh-rejected', result['code'])
        self.assertEqual([], self.source.calls)

    def test_tls_verification_is_required(self):
        self.f.env.pop('SSL_CERT_FILE')
        self.restart()
        self.assertNotEqual('Executed', self.call()['status'])
        self.assertEqual([], self.source.paths)

    def test_source_error_and_oversize_are_not_empty(self):
        for mode in ('error', 'oversized', 'malformed'):
            self.source.mode = mode
            result = self.call(self.caps[1], dict(when='2026-12-15'))
            self.assertNotEqual('Executed', result['status'], result)
            self.assertNotIn('SENSITIVE_SOURCE_ERROR', json.dumps(result))
            self.assertIsNone(result.get('data'))

    def test_redirect_is_not_followed(self):
        self.source.mode = 'redirect'
        self.assertNotEqual('Executed', self.call()['status'])
        self.assertFalse(any(path.endswith('/trap') for _, path in self.source.paths))

    def test_private_modes_and_symlinks_are_rejected(self):
        self.file.chmod(0o644)
        self.assertNotEqual('Executed', self.call()['status'])
        self.file.chmod(0o600)
        real = self.private/'original.json'
        self.file.rename(real)
        self.file.symlink_to(real)
        self.assertNotEqual('Executed', self.call()['status'])
        self.assertEqual([], self.source.paths)

    def test_credentials_cannot_be_loaded_from_a_git_tree(self):
        (self.private/'.git').write_text('gitdir: owned-fixture')
        self.assertNotEqual('Executed', self.call()['status'])
        self.assertEqual([], self.source.paths)

    def test_all_day_calendar_labels_have_an_exclusive_end_date(self):
        self.source.events = [dict(title='Owned synthetic all-day event', startsAtUtc='2026-12-14T00:00:00Z',
                                   endsAtUtc='2026-12-15T00:00:00Z', allDay=True, status='scheduled')]
        result = self.call(self.caps[1], dict(when='2026-12-15'))
        self.assertEqual('Executed', result['status'], result)
        self.assertEqual('empty', result['data']['status'])
        self.source.events[0].update(startsAtUtc='2026-12-15T00:00:00Z', endsAtUtc='2026-12-16T00:00:00Z')
        result = self.call(self.caps[1], dict(when='2026-12-15'))
        self.assertEqual(1, len(result['data']['members'][0]['events']))

    def test_unknown_time_zone_authority_blocks_relative_date_before_network(self):
        self.connection.pop('householdTimeZone')
        self.connection.pop('timeZoneAuthority')
        self.restart()
        result = self.call(self.caps[1], dict(when='next-tuesday'))
        self.assertEqual('household-time-zone-not-established', result['code'])
        self.assertEqual([], self.source.paths)

    def test_changed_or_missing_source_time_zone_blocks_agenda(self):
        for zone in ('Europe/London', None):
            self.source.zone = zone
            result = self.call(self.caps[1], dict(when='2026-12-15'))
            self.assertEqual('household-time-zone-authority-mismatch', result['code'])
        self.assertFalse(any(c['name'] == 'agenda_get' for c in self.source.calls))

    def test_write_and_model_supplied_identity_are_rejected(self):
        self.assertEqual('Denied', self.call('domusmind.agenda.write')['status'])
        self.assertEqual('InvalidRequest', self.call(arguments=dict(agent='shepherd'))['status'])
        self.assertEqual('InvalidRequest', self.call(self.caps[1], dict(when='2026-12-15', householdId=HOME))['status'])
        self.assertEqual('Denied', self.call(request=dict(node='node-almorox'))['status'])
        self.assertEqual([], self.source.paths)

    def test_exact_independent_policy_is_required(self):
        self.config['principals'][0]['grants'] = []
        self.restart()
        self.assertEqual('Denied', self.call()['status'])
        self.assertEqual([], self.source.paths)

    def test_isolated_shepherd_maf_uses_only_typed_agenda_tools(self):
        self.f.server.RequestHandlerClass = AgendaModel
        self.f.server.agenda_requests = []
        result = self.f.host('shepherd', ['--prompt', '¿Qué tienen los niños el martes?'], isolated=True)
        self.assertEqual(0, result.returncode, result.stderr)
        self.assertIn('HERD_OK', result.stdout)
        requests = self.f.server.agenda_requests
        self.assertEqual(3, len(requests))
        text = json.dumps(requests)
        self.assertIn('ReadChildrenAgenda', text)
        self.assertNotIn(self.source.token, text)
        self.assertNotIn(self.source.refresh, text)
        self.assertNotIn(str(self.file), text)
        self.assertEqual(['household_members_list', 'household_members_list', 'agenda_get'], [x['name'] for x in self.source.calls])
