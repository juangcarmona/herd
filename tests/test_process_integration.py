"""Independent processes, kernel peer authentication, real MAF and a fake OpenAI server."""
import contextlib
import http.client
import http.server
import json
import os
from pathlib import Path
import shutil
import socket
import subprocess
import tempfile
import threading
import time
import unittest
import uuid
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
DOTNET = shutil.which('dotnet')


def uds(path, route, payload=None, headers=None):
    connection = http.client.HTTPConnection('herd.local', timeout=15)
    connection.sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    try:
        connection.sock.connect(str(path))
    except BaseException:
        connection.close()
        raise
    body = json.dumps(payload) if payload is not None else None
    h = {'Content-Type': 'application/json', **(headers or {})}
    connection.request('POST' if payload is not None else 'GET', route, body, h)
    response = connection.getresponse()
    result = (response.status, response.read().decode())
    connection.close()
    return result


class Model(http.server.BaseHTTPRequestHandler):
    lock = threading.Lock()
    active = peak = calls = 0
    mode = 'normal'
    dolphin_instructions = ''
    cricket_instructions = ''
    skill_requests = []
    budget_requests = []
    telemetry_requests = []

    def log_message(self, *_):
        pass

    def do_POST(self):
        data = json.loads(self.rfile.read(int(self.headers['Content-Length'])))
        with Model.lock:
            Model.active += 1
            Model.peak = max(Model.peak, Model.active)
            Model.calls += 1
        try:
            if Model.mode == 'disconnect':
                self.connection.shutdown(socket.SHUT_RDWR); self.connection.close(); return
            if Model.mode == 'fail':
                self.send_response(503); self.end_headers(); return
            if Model.mode == 'slow':
                time.sleep(.8)
            messages = data['messages']
            if Model.mode in ('budget-context', 'network-context'):
                Model.budget_requests.append(data)
            if Model.mode == 'telemetry':
                Model.telemetry_requests.append(data)
            if Model.mode.startswith('skills'):
                Model.skill_requests.append(data)
            if Model.mode == 'dolphin':
                Model.dolphin_instructions = '\n'.join(m['content'] for m in messages if m['role'] == 'system' and isinstance(m.get('content'), str))
            if Model.mode == 'cricket':
                Model.cricket_instructions = '\n'.join(m['content'] for m in messages if m['role'] == 'system' and isinstance(m.get('content'), str))
            proposal_only = data.get('tools') and all(t['function']['name'] == 'ProposeBastionCleanup' for t in data['tools'])
            if data.get('tools') and not (Model.mode == 'budget-context' and proposal_only) and (Model.mode == 'loop' or not any(m['role'] == 'tool' for m in messages)):
                message = {'role': 'assistant', 'content': None, 'tool_calls': [{'id': 'tool-one', 'type': 'function', 'function': {'name': 'ReadCapability', 'arguments': json.dumps({'capability': 'system.health.read', 'node': 'bastion', 'resource': 'host'})}}]}
                if Model.mode == 'maintenance-proposal':
                    message['tool_calls'][0]['function'] = dict(name='ProposeBastionCleanup', arguments='{}')
                if Model.mode == 'telemetry':
                    message['tool_calls'][0]['function'] = dict(name='ReadNodeTelemetry', arguments=json.dumps({'node': 'node-almorox', 'lookbackMinutes': 15}))
                if Model.mode == 'network-context':
                    message['tool_calls'] = [dict(id='network-'+str(i), type='function', function=dict(name='ReadCapability',
                        arguments=json.dumps(dict(capability='network.topology.read', node=node, resource='network'))))
                        for i, node in enumerate(['bastion', 'node-home', 'node-almorox'])]
                if Model.mode == 'dolphin':
                    message['tool_calls'][0]['function']['arguments'] = json.dumps({'capability': 'ai.news.read', 'node': 'bastion', 'resource': 'ai-news'})
                if Model.mode == 'cricket':
                    message['tool_calls'][0]['function']['arguments'] = json.dumps({'capability': 'conferences.opportunities.read', 'node': 'bastion', 'resource': 'conferences'})
            else:
                message = {'role': 'assistant', 'content': 'HERD_OK: evidence received; no actuation.'}
                if Model.mode == 'console':
                    message['content'] = '## HERD_OK · Observaciones\n\n**Lectura de prueba** con `evidencia simulada`.\n\n| Dispositivo | Estado |\n| --- | --- |\n| Sensor de prueba | Observado |\n\n```text\nfixture: no live infrastructure claims\n```\n\n<img src=x onerror="window.__injected=true">'
                if Model.mode == 'dolphin':
                    message['content'] = json.dumps({'items': [{'id': 'a' * 20, 'title': 'Un avance de prueba', 'summary': 'Evidencia simulada para agentes.'}]})
                if Model.mode == 'cricket':
                    message['content'] = json.dumps({'recommendations': [{'id': 'a' * 20, 'reason': 'Encaja con la ingeniería de software.', 'proposalTitle': 'Una charla de ingeniería'}]})
            if Model.mode.startswith('skills'):
                count = len(Model.skill_requests)
                if Model.mode == 'skills-deny' and count == 1:
                    attempts = [('load_skill', {'skillName': 'review-pr'}), ('read_skill_resource', {'skillName': 'write-like-human', 'resourceName': '../secret.md'}), ('run_skill_script', {'skillName': 'write-like-human', 'scriptName': 'anything'})]
                    message = {'role': 'assistant', 'content': None, 'tool_calls': [{'id': f'deny-{i}', 'type': 'function', 'function': {'name': name, 'arguments': json.dumps(args)}} for i, (name, args) in enumerate(attempts)]}
                elif Model.mode == 'skills-budget' and count == 1:
                    message = {'role': 'assistant', 'content': None, 'tool_calls': [{'id': f'read-{i}', 'type': 'function', 'function': {'name': 'read_skill_resource', 'arguments': json.dumps({'skillName': 'write-like-human', 'resourceName': 'references/voice.md'})}} for i in range(9)]}
                elif Model.mode != 'skills' and count > 1:
                    message = {'role': 'assistant', 'content': 'HERD_OK'}
                elif count <= 2:
                    tool = 'load_skill' if count == 1 else 'read_skill_resource'
                    arguments = {'skillName': 'write-for-llms'}
                    if count == 2: arguments['resourceName'] = 'references/examples.md'
                    message = {'role': 'assistant', 'content': None, 'tool_calls': [{'id': f'skill-{count}', 'type': 'function', 'function': {'name': tool, 'arguments': json.dumps(arguments)}}]}
                else:
                    message = {'role': 'assistant', 'content': 'HERD_OK'}
            value = {'id': 'chatcmpl-test', 'object': 'chat.completion', 'created': int(time.time()), 'model': data['model'], 'choices': [{'index': 0, 'message': message, 'finish_reason': 'tool_calls' if 'tool_calls' in message else 'stop'}], 'usage': {'prompt_tokens': 20, 'completion_tokens': 10, 'total_tokens': 30}}
            if Model.mode == 'truncated':
                value['choices'][0]['finish_reason'] = 'length'
            raw = json.dumps(value).encode()
            self.send_response(200); self.send_header('Content-Type', 'application/json'); self.send_header('Content-Length', str(len(raw))); self.end_headers(); self.wfile.write(raw)
        except BrokenPipeError:
            pass
        finally:
            with Model.lock:
                Model.active -= 1


class Fixture:
    def __init__(self, identity='suricata', real=False, operator=False, skill_bindings=None, budgets=None, configure=None,
                 gateway=None):
        self.temp = tempfile.TemporaryDirectory(prefix='herd-it-')
        self.dir = Path(self.temp.name)
        self.socket = self.dir/'gateway.sock'
        self.server = None
        self.log = (self.dir/'process.log').open('w+')
        self.env = {**os.environ, 'DOTNET_PROCESSOR_COUNT': '2', 'HERD_SOCKET': str(self.socket)}
        config = json.loads((ROOT/'config/runtime.example.json').read_text())
        config['skillCatalogFile'] = str(ROOT/'.state/runtime-skills.json')
        agents = self.dir/'agents'; shutil.copytree(ROOT/'agents', agents)
        for p in agents.glob('*/agent.json'):
            a = json.loads(p.read_text()); a['budgets']['maxRunsPerHour'] = 120
            if skill_bindings is not None and a['name'] == identity:
                a['skills'] = skill_bindings
            if budgets is not None and a['name'] == identity:
                a['budgets'].update(budgets)
            if real:
                a['budgets']['maxIterations'] = 2; a['budgets']['maxOutputTokens'] = 512
            p.write_text(json.dumps(a))
        if identity == 'dolphin':
            config['principals'] = [{'uid': os.getuid(), 'name': 'dolphin', 'kind': 'agent', 'nodes': ['bastion'], 'grants': [{'capability': 'ai.news.read', 'node': 'bastion', 'resource': 'ai-news'}]}]
            snapshot = self.dir/'ai-news.json'
            snapshot.write_text(json.dumps({'observedAt': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), 'articles': [{'id': 'a' * 20, 'title': 'Synthetic agent research'}]}))
            config['aiNewsFile'] = str(snapshot)
        elif identity == 'cricket':
            config['principals'] = [{'uid': os.getuid(), 'name': 'cricket', 'kind': 'agent', 'nodes': ['bastion'], 'grants': [{'capability': 'conferences.opportunities.read', 'node': 'bastion', 'resource': 'conferences'}]}]
            snapshot = self.dir/'conference-snapshot.json'
            snapshot.write_text(json.dumps({'observedAt': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), 'profile': {'topics': ['software engineering']}, 'opportunities': [{'id': 'a' * 20, 'name': 'Synthetic engineering conference', 'url': 'https://sessionize.com/fixture/'}]}))
            config['conferenceOpportunitiesFile'] = str(snapshot)
        elif identity.startswith('edge-'):
            config['principals'] = [{'uid': os.getuid(), 'name': identity, 'kind': 'edge', 'nodes': ['node-test'], 'grants': [{'capability': 'system.health.read', 'node': 'node-test', 'resource': 'host'}]}]
        else:
            if not operator:
                config['principals'] = [p for p in config['principals'] if p['name'] == identity]
            config['principals'][0]['uid'] = os.getuid()
        config.update(socketPath=str(self.socket), stateDirectory=str(self.dir/'control'), agentsDirectory=str(agents), collectorDirectory=str(ROOT/'src/collector'))
        if not real:
            self.server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Model)
            threading.Thread(target=self.server.serve_forever, daemon=True).start()
            config['inferenceProfiles']['local']['endpoint'] = f'http://127.0.0.1:{self.server.server_port}/v1'
        if configure is not None:
            configure(config, self.dir, agents)
        cfg = self.dir/'runtime.json'; cfg.write_text(json.dumps(config))
        self.env['HERD_RUNTIME_CONFIG'] = str(cfg)
        if operator:
            self.env.update(HERD_OPERATOR_HOST='127.0.0.1', HERD_AGENT_CATALOG=str(self.dir/'catalog.json'), HERD_ALLOW_APPLY='0')
        gateway = gateway or ROOT/'src/Herd.ControlPlane/bin/Debug/net10.0/Herd.ControlPlane.dll'
        self.process = subprocess.Popen([DOTNET, str(gateway)], env=self.env, stdout=self.log, stderr=subprocess.STDOUT)
        for _ in range(150):
            if self.process.poll() is not None:
                self.log.seek(0); raise RuntimeError(self.log.read())
            try:
                if uds(self.socket, '/health/live')[0] == 200:
                    break
            except (OSError, http.client.HTTPException):
                pass
            time.sleep(.1)
        else:
            self.close(); raise RuntimeError('Gateway startup timed out')

    def close(self):
        self.process.terminate()
        try:
            self.process.wait(timeout=8)
        except subprocess.TimeoutExpired:
            self.process.kill(); self.process.wait()
        if self.server:
            self.server.shutdown(); self.server.server_close()
        self.log.close(); self.temp.cleanup()

    def host(self, name='suricata', extra=None, isolated=False):
        state = self.dir/('agent-' + uuid.uuid4().hex); state.mkdir()
        command = [DOTNET, str(ROOT/'src/Herd.AgentHost/bin/Debug/net10.0/Herd.AgentHost.dll'), '--agent', name] + (extra or [])
        if isolated:
            command = ['/usr/bin/python3', str(ROOT/'run/isolate_agent.py'), '--state', str(state), '--read', str(ROOT/'src/Herd.AgentHost/bin/Debug/net10.0'), '--', *command]
        return subprocess.run(command, env={**self.env, 'HERD_AGENT_STATE': str(state)}, capture_output=True, text=True, timeout=30)


class CricketIntegration(unittest.TestCase):
    def test_isolated_cricket_maf_reads_scoped_snapshot(self):
        previous = Model.mode
        Model.mode = 'cricket'
        Model.cricket_instructions = ''
        f = Fixture('cricket')
        try:
            result = f.host('cricket', isolated=True)
            self.assertEqual(0, result.returncode, result.stderr)
            value = json.loads(result.stdout.strip())
            self.assertEqual('a' * 20, value['recommendations'][0]['id'])
            self.assertNotIn('Human-facing operator presentation', Model.cricket_instructions)
            self.assertNotIn('markdown table', Model.cricket_instructions.lower())
            audit = [json.loads(line) for line in (f.dir/'control/audit.jsonl').read_text().splitlines()]
            self.assertTrue(any(row['capability'] == 'conferences.opportunities.read' and row['decision'] == 'Executed' for row in audit))
            self.assertFalse(any(row['capability'] == 'system.health.read' and row['decision'] == 'Executed' for row in audit))
        finally:
            Model.mode = previous
            f.close()


class DolphinIntegration(unittest.TestCase):
    def test_isolated_dolphin_reads_only_its_news_snapshot(self):
        previous = Model.mode
        Model.mode = 'dolphin'
        Model.dolphin_instructions = ''
        f = Fixture('dolphin')
        try:
            result = f.host('dolphin', isolated=True)
            self.assertEqual(0, result.returncode, result.stderr)
            self.assertNotIn('Human-facing operator presentation', Model.dolphin_instructions)
            self.assertNotIn('markdown table', Model.dolphin_instructions.lower())
            self.assertEqual('a' * 20, json.loads(result.stdout.strip())['items'][0]['id'])
            skill = (ROOT/'.agents/skills/write-like-human/SKILL.md').read_text().split('---\n', 2)[2].strip()
            voice = (ROOT/'.agents/skills/write-like-human/references/voice.md').read_text().strip()
            self.assertIn(skill, Model.dolphin_instructions)
            self.assertIn(voice, Model.dolphin_instructions)
            self.assertIn('Write plain, idiomatic Spanish', Model.dolphin_instructions)
            audit = [json.loads(line) for line in (f.dir/'control/audit.jsonl').read_text().splitlines()]
            self.assertTrue(any(r['capability'] == 'ai.news.read' and r['decision'] == 'Executed' for r in audit))
            self.assertFalse(any(r['capability'] not in ('ai.news.read', 'inference', 'run') and r['decision'] == 'Executed' for r in audit))
        finally:
            Model.mode = previous
            f.close()


class ExecutionBudgetIntegration(unittest.TestCase):
    def test_default_generation_has_no_token_cap_but_keeps_brevity_guidance(self):
        previous = Model.mode
        Model.mode = 'budget-context'; Model.budget_requests = []
        f = Fixture()
        try:
            result = f.host('suricata', isolated=True)
            self.assertEqual(0, result.returncode, result.stderr)
            self.assertEqual(2, len(Model.budget_requests))
            for request in Model.budget_requests:
                self.assertNotIn('max_tokens', request)
                self.assertNotIn('max_completion_tokens', request)
                system = '\n'.join(m['content'] for m in request['messages'] if m['role'] == 'system')
                self.assertIn('Brevity is a preference', system)
                self.assertIn('execution deadline still apply', system)
        finally:
            Model.mode = previous
            f.close()

    def test_truncated_output_is_not_executed_or_retried_and_usage_is_retained(self):
        previous = Model.mode
        Model.mode = 'truncated'
        f = Fixture()
        try:
            result = f.host('suricata', isolated=True)
            self.assertNotEqual(0, result.returncode)
            status, raw = uds(f.socket, '/telemetry')
            self.assertEqual(200, status)
            telemetry = json.loads(raw)
            self.assertEqual(1, len(telemetry['samples']))
            self.assertEqual('output-limit', telemetry['samples'][0]['status'])
            self.assertEqual(30, telemetry['samples'][0]['totalTokens'])
            self.assertFalse(any(event['capability'] == 'system.health.read' for event in telemetry['events']))
            self.assertEqual('configured-not-probed', json.loads(uds(f.socket, '/health/ready')[1])['inference'])
            Model.mode = 'normal'
            self.assertEqual(0, f.host('suricata', isolated=True).returncode)
        finally:
            Model.mode = previous
            f.close()

    def test_real_maf_receives_nondefault_configured_budget_and_deadline(self):
        previous = Model.mode
        Model.mode = 'budget-context'; Model.budget_requests = []
        f = Fixture(budgets={'maxOutputTokens': 1733, 'maxToolCalls': 3})
        try:
            result = f.host('suricata', isolated=True)
            self.assertEqual(0, result.returncode, result.stderr)
            self.assertEqual(2, len(Model.budget_requests))
            status, telemetry = uds(f.socket, '/telemetry')
            self.assertEqual(200, status)
            deadline = json.loads(telemetry)['runs'][0]['deadline']
            for request in Model.budget_requests:
                system = '\n'.join(m['content'] for m in request['messages'] if m['role'] == 'system')
                budget_line = next(line for line in system.splitlines() if line.startswith('Authenticated execution budget: '))
                context = json.loads(budget_line.removeprefix('Authenticated execution budget: '))
                self.assertEqual(1733, context['budgets']['maxOutputTokens'])
                self.assertEqual(3, context['budgets']['maxToolCalls'])
                self.assertEqual(deadline, context['deadlineUtc'])
                self.assertEqual(1733, request.get('max_tokens', request.get('max_completion_tokens')))
                self.assertIn('not a balance of remaining shared allowance', system)
                self.assertIn('Invoke required tools before explanation', system)
        finally:
            Model.mode = previous
            f.close()


class NativeSkillIntegration(unittest.TestCase):
    def test_native_progressive_loading_and_required_context(self):
        previous = Model.mode
        Model.mode = 'skills'; Model.skill_requests = []
        f = Fixture('dolphin', skill_bindings={'required': ['write-like-human'], 'optional': ['write-for-llms']})
        try:
            status, raw = uds(f.socket, '/agent')
            bundles = json.loads(raw)['skills']
            self.assertEqual({'write-like-human', 'write-for-llms'}, {b['name'] for b in bundles})
            result = f.host('dolphin', isolated=True)
            self.assertEqual(0, result.returncode, result.stderr)
            requests = Model.skill_requests
            self.assertEqual(3, len(requests))
            required = (ROOT/'.agents/skills/write-like-human/SKILL.md').read_text().strip()
            optional = (ROOT/'.agents/skills/write-for-llms/SKILL.md').read_text().strip()
            for request in requests:
                system = '\n'.join(m['content'] for m in request['messages'] if m['role'] == 'system')
                self.assertIn(required, system)
                self.assertLess(system.index(required), system.index('# Dolphin: AI research'))
                self.assertIn('Preserve its exact output format', system)
            initial = json.dumps(requests[0]['messages'])
            self.assertNotIn(optional, initial)
            tools = {t['function']['name'] for t in requests[0]['tools']}
            self.assertIn('load_skill', tools)
            self.assertIn('read_skill_resource', tools)
            self.assertFalse(any('script' in name for name in tools))
            responses = [m['content'] for m in requests[2]['messages'] if m['role'] == 'tool']
            self.assertTrue(any('Write for LLMs' in str(value) or optional in str(value) for value in responses), responses)
            self.assertFalse(any('Error' in str(value) or 'not found' in str(value) for value in responses), responses)
        finally:
            Model.mode = previous
            f.close()

    def test_unassigned_traversal_and_scripts_are_denied(self):
        previous = Model.mode
        Model.mode = 'skills-deny'; Model.skill_requests = []
        f = Fixture('dolphin')
        try:
            result = f.host('dolphin', isolated=True)
            self.assertEqual(0, result.returncode, result.stderr)
            tools = [m['content'] for m in Model.skill_requests[-1]['messages'] if m['role'] == 'tool']
            self.assertEqual(3, len(tools))
            self.assertTrue(all('Error' in str(value) or 'not found' in str(value) or 'not available' in str(value) for value in tools), tools)
        finally:
            Model.mode = previous; f.close()

    def test_dynamic_resource_budget(self):
        previous = Model.mode
        Model.mode = 'skills-budget'; Model.skill_requests = []
        f = Fixture('dolphin')
        try:
            result = f.host('dolphin', isolated=True)
            self.assertEqual(0, result.returncode, result.stderr)
            tools = [str(m['content']) for m in Model.skill_requests[-1]['messages'] if m['role'] == 'tool']
            self.assertEqual(9, len(tools))
            self.assertEqual(8, sum('Error' not in value for value in tools), tools)
            self.assertEqual(1, sum('Error' in value for value in tools), tools)
        finally:
            Model.mode = previous; f.close()


class GatewayRecovery(unittest.TestCase):
    def test_killed_gateway_recovers_its_stale_socket(self):
        f = Fixture()
        try:
            f.process.kill(); f.process.wait(8)
            self.assertTrue(f.socket.exists())
            f.process = subprocess.Popen([DOTNET, str(ROOT/'src/Herd.ControlPlane/bin/Debug/net10.0/Herd.ControlPlane.dll')], env=f.env, stdout=f.log, stderr=subprocess.STDOUT)
            for _ in range(100):
                try:
                    if uds(f.socket, '/health/live')[0] == 200: break
                except OSError: pass
                time.sleep(.1)
            else: self.fail('Gateway did not recover its stale socket')
        finally: f.close()

    def test_gateway_refuses_to_delete_regular_file(self):
        f = Fixture()
        try:
            f.process.terminate(); f.process.wait(8)
            f.socket.unlink(missing_ok=True); f.socket.write_text('operator data')
            result = subprocess.run([DOTNET, str(ROOT/'src/Herd.ControlPlane/bin/Debug/net10.0/Herd.ControlPlane.dll')], env=f.env, capture_output=True, timeout=10)
            self.assertNotEqual(0, result.returncode)
            self.assertEqual('operator data', f.socket.read_text())
        finally: f.close()


class ProcessIntegration(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        Model.mode = 'normal'; cls.f = Fixture()

    @classmethod
    def tearDownClass(cls):
        cls.f.close()

    def test_00_telemetry_never_returns_other_principals(self):
        # The real kernel-authenticated process is Suricata; a header cannot select Spider.
        status, raw = uds(self.f.socket, '/telemetry', headers={'X-Herd-Agent':'spider'})
        self.assertEqual(200, status)
        value = json.loads(raw)
        self.assertEqual('suricata', value['agent'])
        self.assertTrue(all(v['principal']=='suricata' for v in value['samples']))
        self.assertTrue(all(v['principal']=='suricata' for v in value['events']))
        self.assertNotIn('eventHash', raw)
        self.assertNotIn('apiKey', raw)
        self.assertIn('admission', value)

    def test_00_second_broker_process_is_rejected(self):
        r = subprocess.run([DOTNET, str(ROOT/'src/Herd.ControlPlane/bin/Debug/net10.0/Herd.ControlPlane.dll')], env=self.f.env, capture_output=True, timeout=10)
        self.assertNotEqual(0, r.returncode)
        self.assertEqual(200, uds(self.f.socket, '/health/live')[0])

    def test_00_manifest_schedule_renders_without_starting_services(self):
        output = self.f.dir/'rendered-timers'
        r = subprocess.run([DOTNET, str(ROOT/'src/Herd.ControlPlane/bin/Debug/net10.0/Herd.ControlPlane.dll'), '--render-timers', str(output)], env=self.f.env, capture_output=True, timeout=10)
        self.assertEqual(0, r.returncode, r.stderr)
        self.assertIn('OnUnitInactiveSec=300s', (output/'herd@suricata.timer.d/schedule.conf').read_text())

    def test_01_kernel_identity_and_maf_tools(self):
        result = self.f.host(extra=['--prompt', 'Read your health evidence.'])
        self.assertEqual(0, result.returncode, result.stderr)
        self.assertIn('HERD_OK', result.stdout)
        audit = (self.f.dir/'control/audit.jsonl').read_text()
        self.assertIn('adapter-completed', audit)
        self.assertNotIn('gpu_memory', audit)

    def test_02_cannot_impersonate_spider_or_self_grant(self):
        r = self.f.host('spider', ['--validate'])
        self.assertNotEqual(0, r.returncode)
        status, _ = uds(self.f.socket, '/runs', {'eventId': 'event-spoof', 'agentId': 'spider'})
        self.assertEqual(400, status)
        _, payload = uds(self.f.socket, '/agent', headers={'X-Agent-Id': 'spider'})
        self.assertEqual('suricata', json.loads(payload)['definition']['name'])

    def test_03_real_isolated_maf_process(self):
        r = self.f.host(extra=['--prompt', 'Read health evidence.'], isolated=True)
        self.assertEqual(0, r.returncode, r.stderr)
        self.assertIn('HERD_OK', r.stdout)

    def test_04_cross_process_inference_bound(self):
        Model.mode = 'slow'; Model.peak = 0
        status, raw = uds(self.f.socket, '/runs', {'eventId': 'process-' + uuid.uuid4().hex})
        self.assertEqual(200, status)
        ticket = json.loads(raw)
        body = {'model': 'local', 'messages': [{'role': 'user', 'content': 'OK'}], 'stream': False}
        # Two independent Python clients compete through one broker, never local semaphores.
        code = "import sys,json;sys.path.insert(0,sys.argv[1]);from test_process_integration import uds;print(uds(sys.argv[2],'/v1/chat/completions',json.loads(sys.argv[3]),{'X-Herd-Execution':sys.argv[4]})[0])"
        command = ['/usr/bin/python3', '-c', code, str(ROOT/'tests'), str(self.f.socket), json.dumps(body), ticket['executionId']]
        clients = [subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True) for _ in range(2)]
        results = [p.communicate(timeout=10) for p in clients]
        self.assertEqual([200, 429], sorted(int(out.strip()) for out, _ in results), results)
        self.assertEqual(1, Model.peak)
        uds(self.f.socket, '/runs/' + ticket['executionId'] + '/close', {})
        Model.mode = 'normal'

    def test_05_bounded_retry_and_unavailable_readiness(self):
        Model.mode = 'fail'; before = Model.calls
        _, raw = uds(self.f.socket, '/runs', {'eventId': 'fail-' + uuid.uuid4().hex})
        ticket = json.loads(raw)
        status, _ = uds(self.f.socket, '/v1/chat/completions', {'model': 'local', 'messages': [{'role': 'user', 'content': 'OK'}]}, {'X-Herd-Execution': ticket['executionId']})
        self.assertEqual(429, status)
        self.assertEqual(2, Model.calls - before)
        self.assertEqual(200, uds(self.f.socket, '/health/live')[0])
        uds(self.f.socket, '/runs/' + ticket['executionId'] + '/close', {})
        Model.mode = 'normal'

    def test_06_missing_policy_fails_startup(self):
        cfg = self.f.dir/'absent.json'
        r = subprocess.run([DOTNET, str(ROOT/'src/Herd.ControlPlane/bin/Debug/net10.0/Herd.ControlPlane.dll')], env={**self.f.env, 'HERD_RUNTIME_CONFIG': str(cfg)}, capture_output=True, timeout=10)
        self.assertNotEqual(0, r.returncode)

    def test_07_expired_and_ungranted_capability(self):
        _, raw = uds(self.f.socket, '/runs', {'eventId': 'cap-' + uuid.uuid4().hex})
        ticket = json.loads(raw)
        request = {'executionId': ticket['executionId'], 'capability': 'vpn.configuration.propose', 'node': 'bastion', 'resource': 'network', 'arguments': {}, 'correlationId': 'test-one', 'idempotencyKey': 'test-one', 'deadline': ticket['deadline'], 'evidence': []}
        status, raw = uds(self.f.socket, '/capabilities', request)
        self.assertEqual(200, status); self.assertEqual('Denied', json.loads(raw)['status'])
        request['deadline'] = '2000-01-01T00:00:00Z'
        self.assertEqual('InvalidRequest', json.loads(uds(self.f.socket, '/capabilities', request)[1])['status'])
        uds(self.f.socket, '/runs/' + ticket['executionId'] + '/close', {})

    def test_08_model_tool_loop_is_bounded(self):
        Model.mode = 'loop'; before = Model.calls
        try:
            self.f.host(extra=['--prompt', 'Read health.'])
            self.assertLessEqual(Model.calls - before, 4)
        finally:
            Model.mode = 'normal'

    def test_09_cancellation_quarantines_ambiguous_upstream(self):
        Model.mode = 'slow'
        status, raw = uds(self.f.socket, '/runs', {'eventId': 'cancel-' + uuid.uuid4().hex})
        self.assertEqual(200, status); ticket = json.loads(raw)
        result = []
        worker = threading.Thread(target=lambda: result.append(uds(self.f.socket, '/v1/chat/completions', {'model': 'local', 'messages': [{'role': 'user', 'content': 'OK'}]}, {'X-Herd-Execution': ticket['executionId']})))
        worker.start()
        for _ in range(100):
            if Model.active:
                break
            time.sleep(.01)
        uds(self.f.socket, '/runs/' + ticket['executionId'] + '/close', {})
        worker.join(timeout=10)
        self.assertFalse(worker.is_alive())
        self.assertEqual(408, result[0][0])
        ready = json.loads(uds(self.f.socket, '/health/ready')[1])
        self.assertEqual('quarantined', ready['inference'])
        self.assertEqual(200, uds(self.f.socket, '/health/live')[0])
        Model.mode = 'normal'


class AgentInitialization(unittest.TestCase):
    def test_implicit_tcp_server_configuration_is_ignored(self):
        with patch.dict(os.environ, {'ASPNETCORE_Kestrel__Endpoints__Unexpected__Url': 'http://127.0.0.1:0'}):
            f = Fixture()
        try:
            self.assertEqual(200, uds(f.socket, '/health/live')[0])
            f.log.flush(); f.log.seek(0)
            listeners = [line for line in f.log.read().splitlines() if 'Now listening on:' in line]
            self.assertEqual(1, len(listeners), listeners)
            self.assertIn('http://unix:', listeners[0])
        finally:
            f.close()

    def test_unexpected_upstream_disconnect_quarantines(self):
        f = Fixture()
        try:
            Model.mode = 'disconnect'
            _, raw = uds(f.socket, '/runs', {'eventId': 'disconnect-test'})
            ticket = json.loads(raw)
            status, _ = uds(f.socket, '/v1/chat/completions', {'model': 'local', 'messages': [{'role': 'user', 'content': 'OK'}]}, {'X-Herd-Execution': ticket['executionId']})
            self.assertEqual(429, status)
            self.assertEqual('quarantined', json.loads(uds(f.socket, '/health/ready')[1])['inference'])
        finally:
            Model.mode = 'normal'; f.close()

    def test_other_role_manifests_initialize_without_inference(self):
        before = Model.calls
        for name in ['hawk', 'spider', 'shepherd']:
            f = Fixture(name)
            try:
                r = f.host(name, ['--validate'], isolated=True)
                self.assertEqual(0, r.returncode, r.stderr)
                self.assertIn('ready:'+name, r.stdout)
            finally:
                f.close()
        self.assertEqual(before, Model.calls)


class EdgeIntegration(unittest.TestCase):
    def test_offline_spool_and_authenticated_reconnect(self):
        f = Fixture('edge-test')
        try:
            cfg = f.dir/'edge.json'; state = f.dir/'edge-state'
            value = {'name': 'edge-test', 'node': 'node-test', 'socketPath': str(f.dir/'absent.sock'), 'stateDirectory': str(state), 'intervalSeconds': 30}
            cfg.write_text(json.dumps(value))
            cmd = [DOTNET, str(ROOT/'src/Herd.EdgeRuntime/bin/Debug/net10.0/Herd.EdgeRuntime.dll'), '--once']
            env = {**f.env, 'HERD_EDGE_CONFIG': str(cfg)}
            off = subprocess.run(cmd, env=env, capture_output=True, text=True, timeout=15)
            self.assertEqual(0, off.returncode, off.stderr); self.assertIn('offline:', off.stdout)
            self.assertIsNotNone(json.loads((state/'pending.json').read_text()))
            value['socketPath'] = str(f.socket); cfg.write_text(json.dumps(value))
            online = subprocess.run(cmd, env=env, capture_output=True, text=True, timeout=15)
            self.assertEqual(0, online.returncode, online.stderr); self.assertIn('delivered', online.stdout)
            self.assertIsNone(json.loads((state/'pending.json').read_text()))
            self.assertEqual(1, len(json.loads((f.dir/'control/observations.json').read_text())))
            self.assertEqual(403, uds(f.socket, '/edge/register', {'node': 'other-node', 'capabilities': ['system.health.read']})[0])
        finally:
            f.close()


if __name__ == '__main__':
    unittest.main()
