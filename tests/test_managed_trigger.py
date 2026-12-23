"""Owned gateway processes for the Cricket source-change trigger."""
import datetime as dt
import json
import os
from pathlib import Path
import subprocess
import time
import unittest
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.request import build_opener, ProxyHandler, Request

from test_process_integration import DOTNET, Fixture, Model, ROOT, uds


class ManagedTriggerJourney(unittest.TestCase):
    url = 'http://127.0.0.1:17640'

    def setUp(self):
        def configure(config, directory, agents):
            config['pack'] = dict(enabled=True, firstResponder='cricket', grants=[],
                                  timeZone='UTC', routinesEnabled=True)
            self.snapshot = directory / 'conference-snapshot.json'
            self.write_snapshot()

        clean_env = {name: os.environ[name] for name in ('HOME', 'PATH', 'LANG') if name in os.environ}
        with patch.dict(os.environ, clean_env, clear=True):
            self.fixture = Fixture('cricket', operator=True, configure=configure)
        self.addCleanup(self.fixture.close)
        self.http = build_opener(ProxyHandler({}))

    def write_snapshot(self, rows=(), statuses=('read',), offset=dt.timedelta()):
        value = dict(observedAt=(dt.datetime.now(dt.timezone.utc) + offset).isoformat(),
                     opportunities=list(rows), sources=[dict(status=state) for state in statuses])
        path = self.snapshot.with_suffix('.tmp')
        path.write_text(json.dumps(value))
        path.replace(self.snapshot)

    def request(self, path, body=None, status=200):
        request = Request(self.url + '/operator/pack' + path,
                          data=json.dumps(body).encode() if body is not None else None,
                          headers={'Content-Type': 'application/json', 'Origin': self.url})
        try:
            response = self.http.open(request, timeout=5)
        except HTTPError as error:
            response = error
        with response:
            value = json.load(response)
            self.assertEqual(status, response.status, value)
            return value

    def stop(self):
        self.fixture.process.kill()
        self.fixture.process.wait(timeout=8)

    def start(self, legacy=None):
        fixture = self.fixture
        binary = legacy or str(ROOT / 'src/Herd.ControlPlane/bin/Debug/net10.0/Herd.ControlPlane.dll')
        fixture.process = subprocess.Popen(
            [DOTNET, binary],
            env=fixture.env, stdout=fixture.log, stderr=subprocess.STDOUT)
        self.wait(lambda: uds(fixture.socket, '/health/live')[0] == 200)

    def wait(self, condition):
        until = time.monotonic() + 8
        while time.monotonic() < until:
            if self.fixture.process.poll() is not None:
                self.fixture.log.seek(0)
                self.fail(self.fixture.log.read())
            try:
                if condition():
                    return
            except OSError:
                pass
            time.sleep(.05)
        self.fail('Owned gateway state did not become ready.')

    def test_silent_scheduled_slot_and_manual_receipts_survive_restart(self):
        calls = Model.calls
        thread = self.request('/threads', dict(title='Managed local trigger', requestKey='trigger-thread'))['id']
        path = f'/threads/{thread}'
        command = dict(name='Check conferences', prompt='Summarize verified CFPs.',
                       agent='cricket', timeZone='UTC', localTime='00:00',
                       days=list(range(7)), confirmed=False, onSourceChange=True)
        legacy = os.getenv('HERD_TRIGGER_ROLLBACK_DLL')
        persisted = self.fixture.dir / 'control/pack-conversations.json'
        if legacy:
            ordinary = self.request(path + '/routines', dict(command, onSourceChange=False, confirmed=True))
            ordinary_route = f"{path}/routines/{ordinary['id']}"
            self.request(ordinary_route + '/pause', {})
            self.stop()
            previous_state = json.loads(persisted.read_text())
            self.assertEqual(1, previous_state['version'])
            self.start(legacy)
            self.assertEqual(ordinary['id'], self.request(path)['routines'][0]['id'])
            self.stop()
            self.start()
            self.request(ordinary_route + '/delete', {})
        preview = self.request(path + '/routines/preview', command)
        self.assertTrue(preview['startsPaused'])
        self.assertEqual('trusted-pack-operator', preview['owner'])
        self.assertEqual([], self.request(path)['routines'])
        self.request(path + '/routines', command, status=409)
        routine = self.request(path + '/routines', dict(command, confirmed=True))
        self.assertTrue(routine['paused'])
        route = f"{path}/routines/{routine['id']}"
        resumed = self.request(route + '/resume', {})
        baseline = self.request(path)
        self.assertTrue(resumed['scheduleApproval'])
        self.assertEqual([], baseline['triggerDecisions'])

        # Seed an eligible slot in the owned state while the fixture gateway is stopped.
        # The real startup scheduler then observes that slot without changing the host clock.
        self.stop()
        data = json.loads(persisted.read_text())
        self.assertEqual(2, data['version'])
        data['routines'][0]['lastSlot'] = (dt.datetime.now(dt.timezone.utc).date() - dt.timedelta(days=1)).isoformat()
        persisted.write_text(json.dumps(data))
        self.start()
        self.wait(lambda: len(self.request(path)['triggerDecisions']) == 1)
        settled = self.request(path)
        receipt, = settled['triggerDecisions']
        self.assertEqual('scheduled', receipt['origin'])
        self.assertEqual(resumed['scheduleApproval'], receipt['scheduleApproval'])
        self.assertEqual('allowed', receipt['decision'])
        self.assertEqual('no-eligible-opportunities', receipt['reason'])
        self.assertEqual('no-news', receipt['workOutcome'])
        self.assertEqual('not-sent', receipt['deliveryOutcome'])
        self.assertRegex(receipt['policyRevision'], '^[0-9A-F]{64}$')
        self.assertEqual(baseline['thread']['messages'], settled['thread']['messages'])
        self.assertEqual([], settled['turns'])
        self.assertEqual(0, settled['usage']['modelRequests'])
        self.assertEqual(204, uds(self.fixture.socket, '/pack/claim', {})[0])

        self.stop()
        self.start()
        restarted = self.request(path)
        self.assertFalse(restarted['routines'][0]['paused'])
        self.assertEqual(resumed['scheduleApproval'], restarted['routines'][0]['scheduleApproval'])
        self.assertEqual([receipt], restarted['triggerDecisions'])
        self.assertEqual(settled['thread']['messages'], restarted['thread']['messages'])
        self.assertEqual([], restarted['turns'])
        artifact = os.getenv('HERD_TRIGGER_SCREENSHOT')
        if artifact:
            subprocess.run(['node', str(ROOT / 'tests/managed_trigger_browser.mjs'),
                            self.url, thread, artifact], check=True, timeout=40)
            self.assertEqual([receipt], self.request(path)['triggerDecisions'])

        # Invalid, stale or partial evidence is an unavailable outcome, not a silent success.
        self.write_snapshot(statuses=('read', 'unavailable'))
        failed = self.request(route + '/run', dict(requestKey='partial'))
        self.assertEqual('source-unavailable', failed['reason'])
        self.assertEqual('unavailable', failed['workOutcome'])
        self.write_snapshot(offset=-dt.timedelta(hours=25))
        self.assertEqual('unavailable', self.request(route + '/run', dict(requestKey='stale'))['workOutcome'])
        self.write_snapshot()
        original = self.snapshot.read_text()
        self.snapshot.write_text(original.replace('"opportunities": []',
            '"opportunities": [{"id":"first","id":"second","deadline":"2099-01-01T00:00:00Z"}]'))
        self.assertEqual('unavailable', self.request(route + '/run', dict(requestKey='duplicate-field'))['workOutcome'])

        saved = self.request(route + '/pause', {})
        self.assertTrue(saved['paused'])
        self.assertIsNone(self.request(path)['managedTriggers'][0].get('nextSlotUtc'))
        row = dict(id='fixture-cfp', name='Synthetic CFP', excerpt='Owned test source',
                   deadline=(dt.datetime.now(dt.timezone.utc) + dt.timedelta(days=1)).isoformat())
        self.write_snapshot(rows=[row])
        result = self.request(route + '/run', dict(requestKey='new-source'))
        self.assertEqual('manual', result['origin'])
        self.assertEqual('queued', result['workOutcome'])
        self.assertEqual(restarted['routines'][0]['lastSlot'], self.request(path)['routines'][0]['lastSlot'])
        self.assertEqual(result, self.request(route + '/run', dict(requestKey='new-source')))
        status, worker = uds(self.fixture.socket, '/pack/claim', {})
        self.assertEqual(200, status, worker)
        self.assertEqual(result['turnId'], json.loads(worker)['turn']['id'])
        self.stop()
        self.start()
        replay = self.request(route + '/run', dict(requestKey='new-source'))
        self.assertEqual(result['id'], replay['id'])
        self.assertEqual('uncertain', replay['workOutcome'])
        paused = self.request(path)
        self.assertTrue(paused['routines'][0]['paused'])
        self.assertIsNone(paused['managedTriggers'][0].get('nextSlotUtc'))
        self.assertEqual(204, uds(self.fixture.socket, '/pack/claim', {})[0])
        self.assertEqual(calls, Model.calls)
        self.assertEqual([result['turnId']], [turn['id'] for turn in self.request(path)['turns']])
        if legacy:
            self.stop()
            before_refusal = persisted.read_bytes()
            older = subprocess.run([DOTNET, legacy], env=self.fixture.env, stdout=subprocess.PIPE,
                                   stderr=subprocess.STDOUT, text=True, timeout=8)
            self.assertNotEqual(0, older.returncode)
            self.assertRegex(older.stdout, r'unsupported-pack-schema|The JSON property .onSourceChange. could not be mapped')
            self.assertEqual(before_refusal, persisted.read_bytes())
            self.start()
            self.assertEqual([result['turnId']], [turn['id'] for turn in self.request(path)['turns']])
        if os.getenv('HERD_TRIGGER_PROOF') == '1':
            print(json.dumps(dict(scheduled=receipt, afterRestart=receipt['id'], workTurnsBeforeRestart=0,
                                  modelCalls=Model.calls-calls, messagesForEmpty=0, interruptedManual=replay,
                                  legacyRefusedManagedState=bool(legacy))))
