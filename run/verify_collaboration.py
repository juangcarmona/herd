#!/usr/bin/env python3
"""Qualify actual isolated Hawk/Spider collaboration with synthetic inference/evidence.

Uses a unique temporary image, containers, volumes and operator state. It never
changes the live Herd image, service, grants or inference server.
"""
import argparse
import http.client
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request
import uuid

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tests'))
from test_process_integration import DOTNET

URL = 'http://127.0.0.1:17640'
TERMINAL = {'completed', 'insufficient-evidence', 'denied', 'failed', 'cancelled', 'expired', 'budget-exceeded', 'uncertain'}


def docker(*args):
    return subprocess.check_output(['docker', *args], text=True).strip()


def http(path, payload=None, headers=None):
    request = urllib.request.Request(URL + path,
        data=json.dumps(payload).encode() if payload is not None else None,
        headers={'Content-Type': 'application/json', 'Origin': URL, **(headers or {})})
    try:
        response = urllib.request.urlopen(request, timeout=15)
    except urllib.error.HTTPError as error:
        response = error
    with response:
        raw = response.read().decode()
        try:
            value = json.loads(raw)
        except ValueError:
            value = raw
        return response.status, value


def wait_for(get, predicate, seconds=90):
    end = time.monotonic() + seconds
    last = None
    while time.monotonic() < end:
        last = get()
        if predicate(last):
            return last
        time.sleep(.15)
    raise AssertionError(f'Fixture condition timed out; last value: {last!r}')


class SyntheticModel(BaseHTTPRequestHandler):
    lock = threading.Lock()
    calls = active = peak = 0
    first_started = threading.Event()
    release_first = threading.Event()
    slow_started = threading.Event()
    release_slow = threading.Event()

    def log_message(self, *_):
        pass

    def do_POST(self):
        data = json.loads(self.rfile.read(int(self.headers['Content-Length'])))
        system = '\n'.join(message['content'] for message in data['messages'] if message['role'] == 'system')
        budget_line = next(line for line in system.splitlines() if line.startswith('Authenticated execution budget: '))
        context = json.loads(budget_line.removeprefix('Authenticated execution budget: '))
        assert context['budgets']['maxOutputTokens'] == data.get('max_tokens', data.get('max_completion_tokens'))
        assert context['deadlineUtc']
        with self.lock:
            type(self).calls += 1
            call_number = type(self).calls
            type(self).active += 1
            type(self).peak = max(type(self).peak, type(self).active)
        try:
            if call_number == 1:
                self.first_started.set()
                assert self.release_first.wait(20), 'Parent escape probe did not release first upstream.'
            messages = data['messages']
            text = json.dumps(messages)
            if 'SLOW_CANCEL' in text:
                self.slow_started.set()
                if not self.release_slow.wait(35):
                    raise AssertionError('Cancellation fixture did not release its upstream.')
            if 'FIXTURE_MACHINE_CONTRACT' in text:
                assert 'Human-facing operator presentation' not in system
                assert 'Markdown table' not in system
                message = {'role': 'assistant', 'content': json.dumps({'contract': 'preserved'})}
            elif 'FIXTURE_TASK_CARD' in text:
                assert 'Human-facing operator presentation' in system
                assert 'preserve any declared machine-readable output contract' in system
                message = {'role': 'assistant', 'content': 'Fictional example; no sensor read was performed.\n\n| Room | Reading |\n| --- | --- |\n| Example room | Unknown |\n\n<img src=x onerror="window.__taskInjected=true">'}
            elif data.get('tools') and not any(m['role'] == 'tool' for m in messages):
                assert data['tools'][0]['function']['name'] == 'ReadCapability'
                message = {'role': 'assistant', 'content': None, 'tool_calls': [{
                    'id': 'synthetic-read', 'type': 'function', 'function': {
                        'name': 'ReadCapability', 'arguments': json.dumps({
                            'capability': 'network.routes.read', 'node': 'bastion', 'resource': 'routes'})}}]}
            elif data.get('tools'):
                assert 'Synthetic' in text, 'Spider must receive actual synthetic adapter data.'
                message = {'role': 'assistant', 'content': 'Spider result: synthetic fixture route received; live connectivity and VPN health unknown.'}
            elif 'childEvidence' in text:
                assert 'Spider result' in text
                outcome = 'insufficient-evidence' if 'FIXTURE_INSUFFICIENT' in text else 'answered'
                message = {'role': 'assistant', 'content': json.dumps({'outcome': outcome, 'summary': [
                    'Investigation complete: synthetic route evidence received from Spider.', 'Live connectivity remains unknown.'], 'details': '## Supporting records\n\n| Check | Observation |\n| --- | --- |\n| Fixture | Synthetic |\n| Live connectivity | Unknown |'})}
                if 'FIXTURE_LONG_DETAIL' in text:
                    message['content'] = json.dumps({'outcome': 'answered', 'summary': ['Synthetic evidence only.'], 'details': 'x' * 12000})
                if 'FIXTURE_LONG_SUMMARY' in text:
                    message['content'] = json.dumps({'outcome': 'answered', 'summary': ['x' * 600] * 4})
            else:
                assert 'directory' in text and 'spider' in text
                decision = 'unsupported' if 'FIXTURE_UNSUPPORTED_HOME' in text else 'clarify' if 'FIXTURE_CLARIFY' in text else 'delegate'
                summary = 'This household question needs Shepherd; this connectivity workflow cannot answer it.' if decision == 'unsupported' else 'Which destination should be investigated?' if decision == 'clarify' else 'Hawk requests Spider connectivity evidence for the authorized bastion/routes scope; synthetic fixture only.'
                message = {'role': 'assistant', 'content': json.dumps({'decision': decision, 'message': summary})}
            result = {'id': 'chatcmpl-synthetic', 'object': 'chat.completion', 'created': int(time.time()),
                'model': data['model'], 'choices': [{'index': 0, 'message': message,
                    'finish_reason': 'tool_calls' if 'tool_calls' in message else 'stop'}],
                'usage': {'prompt_tokens': 20, 'completion_tokens': 10, 'total_tokens': 30}}
            if 'FIXTURE_TRUNCATED' in text:
                result['choices'][0]['finish_reason'] = 'length'
            raw = json.dumps(result).encode()
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Content-Length', str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)
        except (BrokenPipeError, ConnectionResetError):
            pass
        finally:
            with self.lock:
                type(self).active -= 1


class CollaborationFixture:
    def __init__(self, browser=False):
        # The live service can bind its LAN address; this fixture needs only loopback.
        with socket.socket() as probe:
            probe.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            try:
                probe.bind(('127.0.0.1', 17640))
            except OSError as error:
                raise RuntimeError('Loopback operator port 17640 is occupied; no process was stopped.') from error
        self.temp = tempfile.TemporaryDirectory(prefix='herd-collaboration-')
        self.dir = Path(self.temp.name)
        self.image = 'herd-collaboration-test:' + uuid.uuid4().hex
        self.owned = []
        self.browser = browser
        self.agent_ui_url = None
        self.process = None
        self.server = None
        self.log = (self.dir / 'fixture.log').open('w+')

    def start(self):
        context = self.dir / 'image'
        context.mkdir()
        # Publish only this candidate into this owned image context; do not invoke
        # build_containers.sh, which intentionally updates the deployment tag.
        for project, output in [('Herd.AgentHost', context / 'app'), ('Herd.ControlPlane', self.dir / 'control-plane')]:
            subprocess.run([DOTNET, 'publish', str(ROOT / 'src' / project), '-c', 'Release', '-o', str(output),
                '--nologo', '--disable-build-servers', '-m:1'], check=True, stdout=self.log, stderr=subprocess.STDOUT)
        for name in ['container_agent.py', 'isolate_agent.py']:
            shutil.copyfile(ROOT / 'run' / name, context / name)
        shutil.copyfile(ROOT / 'deploy/container/Dockerfile', context / 'Dockerfile')
        subprocess.run(['docker', 'build', '--tag', self.image, str(context)], check=True,
            stdout=self.log, stderr=subprocess.STDOUT)
        self.dir.chmod(0o755)
        folder = self.dir / 'socket'
        folder.mkdir()
        folder.chmod(0o2755)
        self.socket = folder / 'gateway.sock'
        agents = self.dir / 'agents'
        shutil.copytree(ROOT / 'agents', agents)
        for path in agents.glob('*/agent.json'):
            document = json.loads(path.read_text())
            document['budgets'].update(maxRunsPerHour=120, maxReservedTokensPerRun=200000)
            path.write_text(json.dumps(document))
        collector = self.dir / 'collector'
        collector.mkdir()
        (collector / 'network_snapshot.py').write_text(
            'import json\nprint(json.dumps({"evidenceKind":"Synthetic","source":"herd-collaboration-fixture",'
            '"routes":[{"destination":"192.0.2.0/24","interface":"fixture0"}],"vpnHealth":"unknown"}))\n')
        self.server = ThreadingHTTPServer(('127.0.0.1', 0), SyntheticModel)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        config = json.loads((ROOT / 'config/runtime.example.json').read_text())
        config.update(socketPath=str(self.socket), stateDirectory=str(self.dir / 'control'),
            agentsDirectory=str(agents), collectorDirectory=str(collector))
        config['inferenceProfiles']['local']['endpoint'] = f'http://127.0.0.1:{self.server.server_port}/v1'
        config['principals'] = [dict(uid=uid, name=name, kind='agent', nodes=['bastion'],
            grants=[dict(capability='network.routes.read', node='bastion', resource='routes')] if name == 'spider' else [])
            for name, uid in [('suricata', 62001), ('hawk', 62002), ('spider', 62003)]]
        config['collaboration'] = dict(enabled=True, grants=[dict(sender='hawk', recipient='spider',
            intent='connectivity.investigate', capability='network.routes.read', node='bastion', resource='routes')])
        cfg = self.dir / 'runtime.json'
        cfg.write_text(json.dumps(config))
        self.env = {**os.environ, 'DOTNET_PROCESSOR_COUNT': '2', 'HERD_RUNTIME_CONFIG': str(cfg),
            'HERD_OPERATOR_HOST': '127.0.0.1', 'HERD_AGENT_CATALOG': str(self.dir / 'catalog.json'), 'HERD_ALLOW_APPLY': '0'}
        self.start_gateway()
        for role, uid in [('hawk', 62002), ('spider', 62003)]:
            name = 'herd-collaboration-' + role + '-' + uuid.uuid4().hex[:8]
            volume = name + '-state'
            self.owned.append((name, volume))
            publish = ['-p', '127.0.0.1::8080'] if self.browser and role == 'hawk' else []
            docker('run', '-d', '--name', name, '--user', f'{uid}:1003', '--group-add', str(os.getgid()), '--read-only', '--cap-drop=ALL',
                '--security-opt=no-new-privileges', '--memory=768m', '--memory-swap=768m', '--cpus=1', '--pids-limit=128',
                *publish, '-v', f'{folder}:/run/herd:ro', '-v', f'{volume}:/state', self.image, role)
            if publish:
                port = json.loads(docker('inspect', name))[0]['NetworkSettings']['Ports']['8080/tcp'][0]['HostPort']
                self.agent_ui_url = 'http://127.0.0.1:' + port + '/'
        wait_for(lambda: http('/operator/conversations/directory'),
            lambda result: result[0] == 200 and all(a['availability'] == 'available' for a in result[1] if a['name'] in ('hawk', 'spider')), 30)

    def start_gateway(self):
        self.process = subprocess.Popen([DOTNET, str(self.dir / 'control-plane/Herd.ControlPlane.dll')],
            env=self.env, stdout=self.log, stderr=subprocess.STDOUT)
        for _ in range(150):
            if self.process.poll() is not None:
                raise RuntimeError('Candidate gateway exited; see fixture diagnostics.')
            try:
                if http('/operator/conversations')[0] == 200:
                    return
            except OSError:
                pass
            time.sleep(.1)
        raise RuntimeError('Candidate gateway startup timed out.')

    def agent_request(self, role, path, payload=None, forged=False, uid=None):
        name = next(name for name, _ in self.owned if '-' + role + '-' in name)
        code = '''import socket,http.client,json,sys
c=http.client.HTTPConnection('herd.local',timeout=10);c.sock=socket.socket(socket.AF_UNIX,socket.SOCK_STREAM);c.sock.connect('/run/herd/gateway.sock')
payload=json.loads(sys.argv[2]);body=json.dumps(payload) if payload is not None else None
c.request('POST' if payload is not None else 'GET',sys.argv[1],body,{'Content-Type':'application/json','X-Herd-Agent':'spider' if sys.argv[3]=='1' else 'forged'})
r=c.getresponse();print(json.dumps([r.status,r.read().decode()]))'''
        args = ['exec'] + (['--user', f'{uid}:1003'] if uid is not None else [])
        return json.loads(docker(*args, name, 'python3', '-c', code, path, json.dumps(payload), '1' if forged else '0'))

    def close(self):
        SyntheticModel.release_first.set()
        SyntheticModel.release_slow.set()
        for name, volume in self.owned:
            subprocess.run(['docker', 'rm', '-f', name], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            subprocess.run(['docker', 'volume', 'rm', volume], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        if self.process is not None and self.process.poll() is None:
            self.process.terminate()
            try:
                self.process.wait(8)
            except subprocess.TimeoutExpired:
                self.process.kill()
                self.process.wait()
        if self.server:
            self.server.shutdown()
            self.server.server_close()
        subprocess.run(['docker', 'image', 'rm', self.image], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        self.log.close()
        self.temp.cleanup()


def verify(fixture, browser):
    status, readiness = http('/operator/conversations/status')
    assert status == 200 and readiness == dict(enabled=True, ready=True, code='ready')
    assert fixture.agent_request('hawk', '/operator/conversations/status')[0] == 403
    status, directory = http('/operator/conversations/directory')
    assert status == 200 and {a['name'] for a in directory} == {'suricata', 'hawk', 'spider'}
    status, identity = fixture.agent_request('hawk', '/agent', forged=True)
    assert status == 200 and json.loads(identity)['definition']['name'] == 'hawk'
    assert fixture.agent_request('hawk', '/agent', uid=62099)[0] == 403
    assert fixture.agent_request('hawk', '/operator/conversations')[0] == 403
    assert fixture.agent_request('hawk', '/collaboration/delegate', dict(taskId='forged', claimId='forged',
        message='Cannot choose another recipient.', idempotencyKey='forged', recipient='shepherd'))[0] == 400
    status, directory = fixture.agent_request('hawk', '/collaboration/directory')
    assert status == 200 and [agent['name'] for agent in json.loads(directory)] == ['spider']
    assert http('/collaboration/directory')[0] == 403
    assert http('/operator/conversations', {'question': 'denied origin', 'idempotencyKey': 'origin'}, {'Origin': 'http://untrusted.invalid'})[0] == 403
    assert http('/operator/conversations', {'question': 'strict body', 'idempotencyKey': 'strict', 'sender': 'spider'})[0] == 400
    command = dict(question='Investigate the synthetic connectivity fixture.', idempotencyKey='fixture-' + uuid.uuid4().hex)
    status, accepted = http('/operator/conversations', command)
    assert status in (200, 202), (status, accepted)
    identifier = accepted['id']
    duplicate = http('/operator/conversations', command)
    assert duplicate[0] in (200, 202) and duplicate[1]['id'] == identifier
    assert http('/operator/conversations', {**command, 'question': 'Conflicting content'})[0] == 409
    assert SyntheticModel.first_started.wait(15), 'Initial MAF attempt must be admitted.'
    assert fixture.agent_request('hawk', '/runs', {'eventId': 'escape-parent'})[0] == 409
    SyntheticModel.release_first.set()
    view = wait_for(lambda: http('/operator/conversations/' + identifier)[1], lambda value: value['status'] in TERMINAL)
    assert view['status'] == 'completed', view
    assert view['usage']['modelCalls'] == 4 and view['usage']['toolCalls'] == 1, view['usage']
    assert SyntheticModel.calls == 4 and SyntheticModel.peak == 1
    assert any(m['sender'] == 'spider' and m['kind'] == 'result' for m in view['messages'])
    assert any(e['classification'] == 'synthetic' for m in view['messages'] for e in m['evidence'])
    assert 'Investigation complete' in json.dumps(view)
    before = SyntheticModel.calls
    fixture.process.terminate()
    fixture.process.wait(8)
    fixture.start_gateway()
    assert http('/operator/conversations/' + identifier)[1] == view
    time.sleep(2)
    assert SyntheticModel.calls == before, 'Gateway restart must not replay completed work.'
    for marker, code in [('FIXTURE_UNSUPPORTED_HOME', 'unsupported-question'), ('FIXTURE_CLARIFY', 'clarification-needed'), ('FIXTURE_TRUNCATED', 'model-output-limit')]:
        before = SyntheticModel.calls
        status, created = http('/operator/conversations', dict(question=marker, idempotencyKey=uuid.uuid4().hex))
        assert status in (200, 202)
        stopped = wait_for(lambda: http('/operator/conversations/' + created['id'])[1], lambda value: value['status'] in TERMINAL)
        assert stopped['status'] == 'failed' and stopped['code'] == code, stopped
        assert stopped['usage']['modelCalls'] == 1 and stopped['usage']['toolCalls'] == 0
        assert SyntheticModel.calls == before + 1 and any(m['kind'] == 'limitation' for m in stopped['messages'])
    status, created = http('/operator/conversations', dict(question='FIXTURE_INSUFFICIENT', idempotencyKey=uuid.uuid4().hex))
    assert status in (200, 202)
    limited = wait_for(lambda: http('/operator/conversations/' + created['id'])[1], lambda value: value['status'] in TERMINAL)
    assert limited['status'] == 'insufficient-evidence' and limited['usage']['toolCalls'] == 1
    for marker, kind, minimum in [('FIXTURE_LONG_SUMMARY', 'answer', 2400), ('FIXTURE_LONG_DETAIL', 'answer-detail', 12000)]:
        status, created = http('/operator/conversations', dict(question=marker, idempotencyKey=uuid.uuid4().hex))
        assert status in (200, 202)
        completed = wait_for(lambda: http('/operator/conversations/' + created['id'])[1], lambda value: value['status'] in TERMINAL)
        assert completed['status'] == 'completed', completed
        assert any(m['kind'] == kind and len(m['text']) >= minimum for m in completed['messages'])
    if browser:
        subprocess.run(['node', str(ROOT / 'run/verify_collaboration.mjs')], cwd=ROOT,
            env={**os.environ, 'HERD_OPERATOR_URL': URL + '/', 'HERD_AGENT_UI_URL': fixture.agent_ui_url}, check=True)
    if browser and SyntheticModel.slow_started.is_set():
        # The browser can win either before or after admission. If it cancelled
        # an admitted request, qualify that actual attempt without starting more
        # work behind the broker's deliberately persistent quarantine.
        pending = next(value for value in http('/operator/conversations')[1]
            if any('SLOW_CANCEL' in message['text'] for message in value['messages']))
        assert pending['status'] == 'cancelled' and pending['usage']['modelCalls'] >= 1
    else:
        # Hold the real upstream after admission, then cancel through the actual API.
        status, pending = http('/operator/conversations', dict(question='SLOW_CANCEL synthetic fixture task', idempotencyKey=uuid.uuid4().hex))
        assert status in (200, 202), (status, pending)
        assert SyntheticModel.slow_started.wait(15), 'A real MAF upstream attempt must be admitted before cancellation.'
        status, cancelled = http('/operator/conversations/' + pending['id'] + '/cancel', {})
        assert status == 200 and cancelled['status'] == 'cancelled', (status, cancelled)
    calls = SyntheticModel.calls
    SyntheticModel.release_slow.set()
    time.sleep(2)
    after = http('/operator/conversations/' + pending['id'])[1]
    assert after['status'] == 'cancelled'
    assert SyntheticModel.calls == calls, 'Cancellation must prevent new model effects.'
    assert after['usage']['modelCalls'] >= 1
    wait_for(lambda: SyntheticModel.active, lambda active: active == 0, 10)
    # A separate, owned state directory gives this crash scenario a fresh broker;
    # it never clears quarantine in an existing store or the live deployment.
    fixture.process.terminate()
    fixture.process.wait(8)
    cfg = Path(fixture.env['HERD_RUNTIME_CONFIG'])
    configuration = json.loads(cfg.read_text())
    configuration['stateDirectory'] = str(fixture.dir / 'crash-control')
    cfg.write_text(json.dumps(configuration))
    fixture.start_gateway()
    SyntheticModel.slow_started.clear()
    SyntheticModel.release_slow.clear()
    status, interrupted = http('/operator/conversations', dict(question='SLOW_CANCEL killed gateway fixture', idempotencyKey=uuid.uuid4().hex))
    assert status in (200, 202)
    assert SyntheticModel.slow_started.wait(15), 'Crash must interrupt an actually admitted upstream request.'
    calls = SyntheticModel.calls
    fixture.process.kill()
    fixture.process.wait(8)
    fixture.start_gateway()
    recovered = http('/operator/conversations/' + interrupted['id'])[1]
    assert recovered['status'] == 'uncertain', recovered
    ready = json.loads(fixture.agent_request('hawk', '/health/ready')[1])
    assert ready['inference'] == 'quarantined', ready
    status, refused = http('/operator/conversations', dict(question='No replay while upstream outcome is uncertain.', idempotencyKey=uuid.uuid4().hex))
    assert status in (200, 202)
    time.sleep(2)
    assert SyntheticModel.calls == calls, 'Restart quarantine must deny another actual upstream effect.'
    SyntheticModel.release_slow.set()
    wait_for(lambda: SyntheticModel.active, lambda active: active == 0, 10)
    assert json.loads(fixture.agent_request('hawk', '/health/ready')[1])['inference'] == 'quarantined'
    return dict(actualContainers=2, distinctKernelIdentities=True, fakeInference=True, syntheticGatewayEvidence=True,
        modelCallsForJourney=4, toolCallsForJourney=1, sharedInferencePeak=SyntheticModel.peak,
        duplicateContentBound=True, strictBodies=True, forgedIdentityIgnored=True, unknownUidDenied=True,
        httpUdsBoundary=True, parentEscapeDenied=True, completedHistorySurvivesGatewayRestart=True,
        noReplayAfterRestart=True, activeCancellation=True, killedGatewayUncertain=True, restartQuarantinePersists=True, browser=browser, realGpuRequests=0)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--browser', action='store_true', help='Run the actual operator browser journey in the same fixture.')
    args = parser.parse_args()
    fixture = CollaborationFixture(browser=args.browser)
    try:
        fixture.start()
        print(json.dumps(verify(fixture, args.browser)))
    except BaseException:
        fixture.log.flush()
        print(fixture.dir.joinpath('fixture.log').read_text()[-16000:], file=sys.stderr)
        for name, _ in fixture.owned:
            try:
                print(name + '\n' + docker('logs', name)[-6000:], file=sys.stderr)
            except subprocess.CalledProcessError:
                pass
        raise
    finally:
        fixture.close()


if __name__ == '__main__':
    main()
