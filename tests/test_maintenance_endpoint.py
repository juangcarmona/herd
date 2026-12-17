"""Native Castor requests cross the actual peer-authenticated gateway without a model."""
import http.client
import json
import os
from pathlib import Path
import subprocess
import time
import unittest
import urllib.error
import urllib.request

from test_process_integration import DOTNET, Fixture, Model, ROOT, uds


class NativeMaintenanceTests(unittest.TestCase):
    def setUp(self):
        self.fixture = Fixture()
        self.addCleanup(self.fixture.close)
        self.host = None
        self.addCleanup(self.stop_host)
        self.config_path = Path(self.fixture.env['HERD_RUNTIME_CONFIG'])
        self.config = json.loads(self.config_path.read_text())
        self.config['principals'] = [{
            'uid': os.getuid(), 'name': 'castor', 'kind': 'agent', 'nodes': ['bastion'],
            'grants': [{'capability': 'maintenance.temp.' + operation,
                        'node': 'bastion', 'resource': 'temporary-files'} for operation in ('plan', 'cleanup')],
        }]
        self.helper = self.fixture.dir / 'helper'
        self.helper.mkdir()
        self.mode = self.fixture.dir / 'policy-mode'
        self.mode.write_text('planned')
        self.operations = self.mode.with_suffix('.operations')
        (self.helper / 'temporary_maintenance.py').write_text('''
import argparse,json,pathlib
p=argparse.ArgumentParser()
p.add_argument('--policy',required=True)
p.add_argument('--operation',choices=['plan','cleanup'],required=True)
p.add_argument('--execution',required=True)
a=p.parse_args()
policy=pathlib.Path(a.policy)
with policy.with_suffix('.operations').open('a') as log:
    log.write(json.dumps(dict(operation=a.operation,executionId=a.execution))+'\\n')
status=policy.read_text() if a.operation=='plan' else 'completed'
print(json.dumps(dict(status=status,executionId=a.execution,planId='fixture-plan',removedEntries=0,removedBytes=0,pressureRemains=True)))
''')
        self.config.update(collectorDirectory=str(self.helper), maintenancePolicyFile=str(self.mode))
        self.model_calls = Model.calls
        self.restart()

    def stop_host(self):
        if self.host is not None:
            self.host.terminate()
            try:
                self.host.wait(8)
            except subprocess.TimeoutExpired:
                self.host.kill()
                self.host.wait()
            self.host = None

    def restart(self):
        self.stop_host()
        self.fixture.process.terminate()
        self.fixture.process.wait(8)
        self.fixture.socket.unlink(missing_ok=True)
        self.config_path.write_text(json.dumps(self.config))
        self.fixture.process = subprocess.Popen(
            [DOTNET, str(ROOT / 'src/Herd.ControlPlane/bin/Debug/net10.0/Herd.ControlPlane.dll')],
            env=self.fixture.env, stdout=self.fixture.log, stderr=subprocess.STDOUT)
        for _ in range(150):
            try:
                if uds(self.fixture.socket, '/health/ready')[0] == 200:
                    break
            except (OSError, http.client.HTTPException):
                pass
            time.sleep(.1)
        else:
            self.fail('Fixture gateway did not become ready')
        state = self.fixture.dir / 'castor-state'
        state.mkdir(exist_ok=True)
        self.host = subprocess.Popen(
            [DOTNET, str(ROOT / 'src/Herd.AgentHost/bin/Debug/net10.0/Herd.AgentHost.dll'),
             '--agent', 'castor', '--serve'],
            env={**self.fixture.env, 'HERD_AGENT_STATE': str(state)},
            stdout=self.fixture.log, stderr=subprocess.STDOUT)
        for _ in range(150):
            if self.host.poll() is not None:
                self.fixture.log.flush()
                self.fail('Fixture Castor process exited unexpectedly')
            try:
                with urllib.request.urlopen('http://127.0.0.1:8080/api/agent', timeout=1) as response:
                    if json.load(response)['name'] == 'castor':
                        break
            except (OSError, ValueError):
                pass
            time.sleep(.1)
        else:
            self.fail('Fixture Castor did not become ready')

    def invoke(self, payload):
        request = urllib.request.Request('http://127.0.0.1:8080/api/maintenance',
                                         data=json.dumps(payload).encode(),
                                         headers={'Content-Type': 'application/json'})
        try:
            response = urllib.request.urlopen(request, timeout=15)
        except urllib.error.HTTPError as error:
            response = error
        with response:
            return response.status, json.load(response)

    def recorded_operations(self):
        return [json.loads(line) for line in self.operations.read_text().splitlines()] if self.operations.exists() else []

    def test_native_cycle_uses_one_authenticated_run_and_zero_model_calls(self):
        status, response = self.invoke({'eventId': 'maintenance-fixture-cycle'})
        self.assertEqual(200, status)
        self.assertEqual('Executed', response['plan']['status'])
        self.assertEqual('Executed', response['cleanup']['status'])
        self.assertEqual('completed', response['cleanup']['data']['status'])
        operations = self.recorded_operations()
        self.assertEqual(['plan', 'cleanup'], [item['operation'] for item in operations])
        self.assertEqual({response['executionId']}, {item['executionId'] for item in operations})
        runs = json.loads((self.fixture.dir / 'control/runs.json').read_text())
        self.assertTrue(runs[response['executionId']]['closed'])
        self.assertEqual(0, runs[response['executionId']]['iterations'])
        self.assertEqual(2, runs[response['executionId']]['tools'])
        self.assertEqual(self.model_calls, Model.calls)
        self.assertEqual(503, self.invoke({'eventId': 'maintenance-fixture-cycle'})[0])
        self.assertEqual(2, len(self.recorded_operations()))

    def test_not_planned_and_ungranted_cleanup_never_reach_helper(self):
        self.mode.write_text('blocked')
        status, response = self.invoke({'eventId': 'maintenance-fixture-blocked'})
        self.assertEqual(200, status)
        self.assertIsNone(response['cleanup'])
        self.assertEqual(['plan'], [item['operation'] for item in self.recorded_operations()])
        self.config['principals'][0]['grants'] = []
        self.restart()
        status, response = self.invoke({'eventId': 'maintenance-fixture-denied'})
        self.assertEqual(200, status)
        self.assertEqual('Denied', response['plan']['status'])
        self.assertIsNone(response['cleanup'])
        self.assertEqual(1, len(self.recorded_operations()))
        self.assertEqual(self.model_calls, Model.calls)

    def test_untrusted_arguments_and_invalid_event_are_rejected_before_run(self):
        for payload in ({'eventId': 'maintenance-fixture-args', 'path': '/tmp'},
                        {'eventId': 'invalid;command'}, {'eventId': 12}):
            self.assertEqual(400, self.invoke(payload)[0])
        self.assertEqual([], self.recorded_operations())
        self.assertEqual(self.model_calls, Model.calls)

    def test_native_agent_rejects_chat_cli_and_background_model_paths(self):
        request = urllib.request.Request('http://127.0.0.1:8080/api/chat',
                                         data=json.dumps({'message': 'Do maintenance'}).encode(),
                                         headers={'Content-Type': 'application/json'})
        with self.assertRaises(urllib.error.HTTPError) as failure:
            urllib.request.urlopen(request, timeout=5)
        self.assertEqual(404, failure.exception.code)
        failure.exception.close()
        for arguments in (['--prompt', 'Do maintenance'], ['--pack-worker'], ['--collaboration-worker'],
                          ['--serve', '--pack-worker']):
            result = self.fixture.host('castor', extra=arguments)
            self.assertNotEqual(0, result.returncode)
            self.assertIn('native-only agent', result.stderr)
        self.assertEqual(self.model_calls, Model.calls)
        self.assertEqual([], self.recorded_operations())

    def test_pack_advice_has_only_proposal_tool_and_cannot_start_maintenance(self):
        self.config['pack'] = dict(enabled=True, firstResponder='castor', grants=[], routinesEnabled=False)
        self.fixture.env.update(HERD_OPERATOR_HOST='127.0.0.1',
                                HERD_AGENT_CATALOG=str(self.fixture.dir / 'catalog.json'), HERD_ALLOW_APPLY='0')
        previous, requests = Model.mode, Model.budget_requests
        Model.mode, Model.budget_requests = 'budget-context', []
        try:
            self.restart()
            def operator(path, payload=None):
                request = urllib.request.Request('http://127.0.0.1:17640/operator/pack' + path,
                    data=None if payload is None else json.dumps(payload).encode(),
                    headers={'Content-Type':'application/json', 'Origin':'http://127.0.0.1:17640'})
                with urllib.request.urlopen(request, timeout=5) as response:
                    return json.load(response)
            thread = operator('/threads', dict(title='Owned advisory conversation', requestKey='owned-castor-thread'))
            operator('/threads/' + thread['id'] + '/messages',
                     dict(message='Explain what evidence you need; do not perform maintenance.', requestKey='owned-castor-message'))
            until = time.monotonic() + 20
            while time.monotonic() < until:
                detail = operator('/threads/' + thread['id'])
                if detail['turns'][0]['status'] not in ('queued', 'running'):
                    break
                time.sleep(.2)
            turn = detail['turns'][0]
            self.assertEqual('completed', turn['status'], turn)
            self.assertIn('HERD_OK', turn['answer'])
            self.assertEqual(1, len(Model.budget_requests))
            self.assertEqual(['ProposeBastionCleanup'], [t['function']['name'] for t in Model.budget_requests[0].get('tools', [])], 'Conversation received execution or host tools')
            self.assertEqual([], self.recorded_operations(), 'Conversation reached the maintenance helper')
            self.assertEqual(self.model_calls + 1, Model.calls)
            until = time.monotonic() + 5
            while time.monotonic() < until:
                runs = json.loads((self.fixture.dir / 'control/runs.json').read_text())
                if runs[turn['ticket']['executionId']]['closed']:
                    break
                time.sleep(.05)
            self.assertTrue(runs[turn['ticket']['executionId']]['closed'])
            self.assertEqual(200, self.invoke({'eventId':'maintenance-after-owned-chat'})[0])
            self.assertEqual(['plan', 'cleanup'], [item['operation'] for item in self.recorded_operations()])
            self.assertEqual(self.model_calls + 1, Model.calls, 'Deterministic maintenance invoked inference')
        finally:
            Model.mode, Model.budget_requests = previous, requests

    def test_confirmed_conversation_uses_native_receipts_without_an_execution_model_call(self):
        self.config['pack'] = dict(enabled=True, firstResponder='castor', grants=[], routinesEnabled=False)
        self.fixture.env.update(HERD_OPERATOR_HOST='127.0.0.1',
                                HERD_AGENT_CATALOG=str(self.fixture.dir / 'catalog.json'), HERD_ALLOW_APPLY='0')
        previous = Model.mode
        Model.mode = 'maintenance-proposal'
        self.addCleanup(setattr, Model, 'mode', previous)
        self.restart()

        def operator(path, payload=None, origin='http://127.0.0.1:17640'):
            request = urllib.request.Request('http://127.0.0.1:17640/operator/pack' + path,
                data=None if payload is None else json.dumps(payload).encode(),
                headers={'Content-Type':'application/json', 'Origin':origin})
            try:
                response = urllib.request.urlopen(request, timeout=5)
            except urllib.error.HTTPError as error:
                response = error
            with response:
                raw = response.read()
                return response.status, json.loads(raw) if raw else None

        _, thread = operator('/threads', dict(title='Owned confirmed cleanup', requestKey='confirmed-cleanup-thread'))
        path = '/threads/' + thread['id']
        operator(path + '/messages', dict(message='Ask Castor to clean Bastion.', requestKey='confirmed-cleanup-message'))
        until = time.monotonic() + 20
        while time.monotonic() < until:
            _, detail = operator(path)
            if detail['maintenance'] and detail['turns'][0]['status'] == 'completed':
                break
            time.sleep(.1)
        self.assertEqual('completed', detail['turns'][0]['status'], detail)
        proposal = detail['maintenance'][0]
        self.assertEqual([], self.recorded_operations(), 'A model proposal executed cleanup')
        self.assertEqual(self.model_calls + 1, Model.calls)
        decision = path + '/maintenance/' + proposal['id']
        self.assertEqual(403, operator(decision, dict(confirmed=True), origin='http://untrusted.invalid')[0])
        self.assertEqual(403, uds(self.fixture.socket, '/operator/pack' + decision, dict(confirmed=True))[0])
        self.assertEqual(400, operator(decision, dict(confirmed=True, path='/unapproved'))[0])
        self.assertEqual(200, operator(decision, dict(confirmed=True))[0])
        self.assertEqual(200, operator(decision, dict(confirmed=True))[0])
        until = time.monotonic() + 20
        while time.monotonic() < until:
            _, detail = operator(path)
            actions = [t for t in detail['turns'] if t.get('maintenanceId')]
            if actions and actions[0]['status'] not in ('queued', 'running'):
                break
            time.sleep(.1)
        self.assertEqual(1, len(actions))
        action = actions[0]
        self.assertEqual('completed', action['status'], action)
        self.assertEqual('Executed', action['maintenanceReceipt']['cleanup']['status'])
        self.assertIn('Storage pressure remains', action['answer'])
        self.assertEqual(['plan', 'cleanup'], [op['operation'] for op in self.recorded_operations()])
        self.assertEqual({action['ticket']['executionId']}, {op['executionId'] for op in self.recorded_operations()})
        self.assertEqual(self.model_calls + 1, Model.calls, 'Native execution used inference')
        self.assertEqual(200, operator(decision, dict(confirmed=True))[0])
        time.sleep(.2)
        self.assertEqual(2, len(self.recorded_operations()), 'Repeated confirmation repeated cleanup')
        self.assertEqual(403, uds(self.fixture.socket, '/pack/maintenance/execute', dict(turnId=action['id'], claimId=action['claimId']))[0])


if __name__ == '__main__':
    unittest.main()
