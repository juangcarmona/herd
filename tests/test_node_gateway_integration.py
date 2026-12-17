"""Disposable localhost PKI and processes; never contacts or enrolls a real node."""
import concurrent.futures
import hashlib
import http.client
import http.server
import threading
import json
import os
from pathlib import Path
import shutil
import socket
import ssl
import subprocess
import tempfile
import time
import unittest
import uuid

from test_process_integration import uds

ROOT = Path(__file__).resolve().parents[1]
RUST = ROOT / 'run/prototypes/node-observer/target/release/herd-node-observer'
CAP = 'node.inventory.read'


def private_json(path, value):
    path.write_text(json.dumps(value))
    path.chmod(0o600)


class NodeFixture:
    def __init__(self, model_endpoint=None):
        self.model_endpoint = model_endpoint
        self.temp = tempfile.TemporaryDirectory(prefix='herd-node-tls-', dir='/tmp')
        self.dir = Path(self.temp.name)
        self.process = None
        self.log = (self.dir / 'control.log').open('w+')
        try:
            self.start()
        except BaseException:
            self.close()
            raise

    def openssl(self, *args):
        subprocess.run(['openssl', *args], cwd=self.dir, check=True,
                       stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, timeout=15)

    def start(self):
        self.openssl('req', '-x509', '-newkey', 'ec', '-pkeyopt',
                     'ec_paramgen_curve:prime256v1', '-nodes', '-days', '1',
                     '-subj', '/CN=Disposable Herd fixture CA', '-keyout', 'ca.key',
                     '-out', 'ca.pem', '-addext', 'basicConstraints=critical,CA:TRUE',
                     '-addext', 'keyUsage=critical,keyCertSign,cRLSign')
        for name, usage, san in [('server', 'serverAuth', 'DNS:localhost,IP:127.0.0.1'),
                                 ('node', 'clientAuth', 'DNS:node-home')]:
            self.openssl('req', '-new', '-newkey', 'ec', '-pkeyopt',
                         'ec_paramgen_curve:prime256v1', '-nodes', '-subj', f'/CN={name}',
                         '-keyout', name + '.key', '-out', name + '.csr')
            (self.dir / (name + '.ext')).write_text(
                f'basicConstraints=critical,CA:FALSE\nkeyUsage=critical,digitalSignature\n'
                f'extendedKeyUsage={usage}\nsubjectAltName={san}\n')
            self.openssl('x509', '-req', '-in', name + '.csr', '-CA', 'ca.pem',
                         '-CAkey', 'ca.key', '-CAcreateserial', '-days', '1',
                         '-extfile', name + '.ext', '-out', name + '.pem')
        for path in self.dir.iterdir():
            path.chmod(0o600)
        der = ssl.PEM_cert_to_DER_cert((self.dir / 'node.pem').read_text())
        self.enrollment = {'node': 'node-home', 'certificateSha256': hashlib.sha256(der).hexdigest(),
                           'runtimeInstances': ['domusmind-prod']}
        self.central_policy = self.dir / 'central-policy.json'
        private_json(self.central_policy, {'nodes': [self.enrollment]})
        self.local_policy = self.dir / 'node-policy.json'
        self.grant = {'originAgent': 'suricata', 'capability': CAP,
                      'node': 'node-home', 'resource': 'inventory'}
        private_json(self.local_policy, {'grants': [self.grant],
                                        'runtimeInstances': ['domusmind-prod']})
        self.projection = self.dir / 'projection.json'
        self.project()
        with socket.socket() as reservation:
            reservation.bind(('127.0.0.1', 0))
            self.port = reservation.getsockname()[1]
        self.socket = self.dir / 'gateway.sock'
        agents = self.dir / 'agents'
        shutil.copytree(ROOT / 'agents/suricata', agents / 'suricata')
        manifest_path = agents / 'suricata/agent.json'
        manifest = json.loads(manifest_path.read_text())
        manifest.update(nodes=['node-home'], requestedCapabilities=[CAP])
        private_json(manifest_path, manifest)
        config = json.loads((ROOT / 'config/runtime.example.json').read_text())
        config['inferenceProfiles']['local']['endpoint'] = self.model_endpoint or 'http://127.0.0.1:1/v1'
        config.update(socketPath=str(self.socket), stateDirectory=str(self.dir / 'control'),
                      agentsDirectory=str(agents), collectorDirectory=str(ROOT / 'src/collector'))
        config['principals'] = [{'uid': os.getuid(), 'name': 'suricata', 'kind': 'agent',
                                 'nodes': ['node-home'], 'grants': [
                                     {'capability': CAP, 'node': 'node-home', 'resource': 'inventory'}]}]
        config['nodeGateway'] = {'listenAddress': '127.0.0.1', 'port': self.port,
                                 'certificateFile': str(self.dir / 'server.pem'),
                                 'privateKeyFile': str(self.dir / 'server.key'),
                                 'trustCertificateFile': str(self.dir / 'ca.pem'),
                                 'policyFile': str(self.central_policy)}
        private_json(self.dir / 'runtime.json', config)
        self.node_config = self.dir / 'node.json'
        private_json(self.node_config, {'node': 'node-home',
                     'endpoint': f'https://localhost:{self.port}',
                     'certificateFile': str(self.dir / 'node.pem'),
                     'privateKeyFile': str(self.dir / 'node.key'),
                     'trustCertificateFile': str(self.dir / 'ca.pem'),
                     'policyFile': str(self.local_policy), 'projectionFile': str(self.projection),
                     'replayFile': str(self.dir / 'replay.json')})
        env = {**os.environ, 'HERD_RUNTIME_CONFIG': str(self.dir / 'runtime.json'),
               'DOTNET_PROCESSOR_COUNT': '2'}
        for key in ('HERD_OPERATOR_HOST', 'HERD_AGENT_CATALOG', 'HERD_ALLOW_APPLY'):
            env.pop(key, None)
        self.process = subprocess.Popen(['dotnet', str(ROOT /
                    'src/Herd.ControlPlane/bin/Debug/net10.0/Herd.ControlPlane.dll')],
                    env=env, stdout=self.log, stderr=subprocess.STDOUT)
        for _ in range(150):
            if self.process.poll() is not None:
                self.log.seek(0)
                raise RuntimeError(self.log.read())
            try:
                if uds(self.socket, '/health/live')[0] == 200:
                    return
            except (OSError, http.client.HTTPException):
                pass
            time.sleep(.1)
        raise RuntimeError('Isolated node gateway failed to start')

    def project(self, age_ms=0):
        now = int(time.time() * 1000) - age_ms
        items = [{'serviceId': 'domusmind', 'instanceId': instance, 'node': 'node-home',
                  'runtimeKind': 'container', 'runtimeId': 'fixture-' + instance,
                  'state': 'active', 'evidenceSource': 'local-runtime-projection',
                  'observedAtMs': now, 'freshnessSeconds': 30}
                 for instance in ['domusmind-prod', 'domusmind-dev']]
        private_json(self.projection, {'node': 'node-home', 'runtimes': items})

    def request(self, resource='inventory', **extra):
        status, body = uds(self.socket, '/runs', {'eventId': 'fixture.' + uuid.uuid4().hex})
        if status != 200:
            raise AssertionError((status, body))
        run = json.loads(body)
        return {'executionId': run['executionId'], 'capability': CAP, 'node': 'node-home',
                'resource': resource, 'arguments': {}, 'correlationId': 'node-fixture',
                'idempotencyKey': 'read.' + uuid.uuid4().hex, 'deadline': run['deadline'],
                'evidence': [], **extra}

    def read(self, command=None):
        request = self.request()
        with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
            try:
                pending = pool.submit(uds, self.socket, '/capabilities', request)
                time.sleep(.15)
                node = subprocess.run(command or [str(RUST), '--connect-once', '--config', str(self.node_config)],
                                      capture_output=True, text=True, timeout=5)
                status, body = pending.result(timeout=5)
            finally:
                uds(self.socket, '/runs/' + request['executionId'] + '/close', {})
        if status != 200:
            raise AssertionError((status, body, node.stderr))
        return json.loads(body), node

    def tls(self, certificate=True):
        context = ssl.create_default_context(cafile=str(self.dir / 'ca.pem'))
        if certificate:
            context.load_cert_chain(str(self.dir / 'node.pem'), str(self.dir / 'node.key'))
        return http.client.HTTPSConnection('localhost', self.port, context=context, timeout=3)

    def close(self):
        if self.process is not None:
            self.process.terminate()
            try:
                self.process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                self.process.kill()
                self.process.wait()
        self.log.close()
        self.temp.cleanup()


class NodeGatewayIntegration(unittest.TestCase):
    def setUp(self):
        self.assertTrue(RUST.is_file(), 'Run check_node_observer.sh before runtime checks')
        self.fixture = NodeFixture()
        self.addCleanup(self.fixture.close)

    def test_kernel_agent_to_rust_read_preserves_selected_instance_and_age(self):
        f = self.fixture
        f.project(age_ms=1000)
        source = json.loads(f.projection.read_text())['runtimes'][0]['observedAtMs']
        result, node = f.read()
        self.assertEqual('Executed', result['status'], (result, node.stderr))
        data = result['data']
        self.assertEqual('suricata', data['originAgent'])
        self.assertEqual('node-home', data['node'])
        sample = data['sample']
        self.assertGreater(sample['resources']['memoryTotalKib'], 0)
        self.assertEqual(['domusmind-prod'], [x['instanceId'] for x in sample['runtimes']])
        self.assertEqual(source, sample['runtimes'][0]['observedAtMs'])
        receipts = json.loads((f.dir / 'control/receipts.json').read_text())
        self.assertTrue(receipts)
        self.assertTrue(all(x['result'].get('data') is None for x in receipts.values()))

    def test_rust_client_completes_read_under_native_node_sandbox(self):
        f = self.fixture
        configuration = json.loads(f.node_config.read_text())
        configuration['endpoint'] = f'https://127.0.0.1:{f.port}'
        for name in ['policy', 'projection', 'state']:
            (f.dir / name).mkdir(mode=0o700)
        f.local_policy.rename(f.dir / 'policy/policy.json')
        f.local_policy = f.dir / 'policy/policy.json'
        f.projection.rename(f.dir / 'projection/runtime.json')
        f.projection = f.dir / 'projection/runtime.json'
        configuration.update(policyFile=str(f.local_policy), projectionFile=str(f.projection),
                             replayFile=str(f.dir / 'state/replay.json'))
        private_json(f.node_config, configuration)
        result, node = f.read(['python3', str(ROOT / 'run/isolate_node.py'),
                              '--config', str(f.node_config), '--executable', str(RUST)])
        self.assertEqual('Executed', result['status'], (result, node.stderr))
        self.assertEqual(0, node.returncode, node.stderr)
        self.assertGreater(result['data']['sample']['resources']['rootDiskTotalBytes'], 0)

    def test_agent_model_uses_node_inventory_tool_with_real_rust_evidence(self):
        received = []
        class Model(http.server.BaseHTTPRequestHandler):
            def log_message(self, *_): pass
            def do_POST(self):
                request = json.loads(self.rfile.read(int(self.headers['Content-Length'])))
                received.append(request)
                done = any(m['role'] == 'tool' for m in request['messages'])
                message = {'role': 'assistant', 'content': 'Fixture inventory read complete'} if done else {
                    'role': 'assistant', 'content': None, 'tool_calls': [{'id': 'inventory-one',
                    'type': 'function', 'function': {'name': 'ReadNodeInventory',
                    'arguments': json.dumps({'node': 'node-home'})}}]}
                raw = json.dumps({'id': 'fixture-node', 'object': 'chat.completion', 'created': int(time.time()),
                    'model': request['model'], 'choices': [{'index': 0, 'message': message,
                    'finish_reason': 'stop' if done else 'tool_calls'}],
                    'usage': {'prompt_tokens': 20, 'completion_tokens': 10, 'total_tokens': 30}}).encode()
                self.send_response(200); self.send_header('Content-Type', 'application/json')
                self.send_header('Content-Length', str(len(raw))); self.end_headers(); self.wfile.write(raw)
        server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Model)
        self.addCleanup(server.server_close); self.addCleanup(server.shutdown)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        fixture = NodeFixture(f'http://127.0.0.1:{server.server_port}/v1')
        self.addCleanup(fixture.close)
        stop = threading.Event()
        def poll():
            while not stop.is_set():
                subprocess.run([str(RUST), '--connect-once', '--config', str(fixture.node_config)],
                               capture_output=True, timeout=5)
                stop.wait(.05)
        worker = threading.Thread(target=poll); worker.start()
        state = fixture.dir / 'agent-state'; state.mkdir(mode=0o700)
        try:
            result = subprocess.run(['dotnet', str(ROOT / 'src/Herd.AgentHost/bin/Debug/net10.0/Herd.AgentHost.dll'),
                '--agent', 'suricata', '--prompt', 'Read node-home resources'],
                env={**os.environ, 'HERD_SOCKET': str(fixture.socket), 'HERD_AGENT_STATE': str(state),
                     'DOTNET_PROCESSOR_COUNT': '2'}, capture_output=True, text=True, timeout=20)
        finally:
            stop.set(); worker.join(timeout=6)
        self.assertEqual(0, result.returncode, result.stderr)
        tool = next(t['function'] for t in received[0]['tools'] if t['function']['name'] == 'ReadNodeInventory')
        self.assertEqual({'node'}, set(tool['parameters']['properties']))
        tool_data = next(json.loads(m['content']) for m in received[-1]['messages'] if m['role'] == 'tool')
        self.assertEqual('Executed', tool_data['status'])
        self.assertEqual('node-home', tool_data['data']['node'])
        self.assertGreater(tool_data['data']['sample']['resources']['memoryTotalKib'], 0)
        self.assertEqual(['domusmind-prod'], [x['instanceId'] for x in tool_data['data']['sample']['runtimes']])

    def test_host_only_enrollment_never_invents_runtime_instances(self):
        f = self.fixture
        f.enrollment['runtimeInstances'] = []
        private_json(f.central_policy, {'nodes': [f.enrollment]})
        private_json(f.local_policy, {'grants': [f.grant], 'runtimeInstances': []})
        result, node = f.read()
        self.assertEqual('Executed', result['status'], (result, node.stderr))
        self.assertEqual([], result['data']['sample']['runtimes'])
        self.assertGreater(result['data']['sample']['resources']['memoryTotalKib'], 0)

    def test_local_policy_denial_and_stale_projection_never_claim_health(self):
        f = self.fixture
        private_json(f.local_policy, {'grants': [], 'runtimeInstances': ['domusmind-prod']})
        result, _ = f.read()
        self.assertNotEqual('Executed', result['status'], result)
        self.assertIsNone(result.get('data'))
        private_json(f.local_policy, {'grants': [f.grant], 'runtimeInstances': ['domusmind-prod']})
        f.project(age_ms=60000)
        result, node = f.read()
        self.assertEqual('Executed', result['status'], (result, node.stderr))
        runtime = result['data']['sample']['runtimes'][0]
        self.assertEqual('unknown', runtime['state'])
        self.assertIsNone(runtime['observedAtMs'])
        self.assertIsNone(runtime['serviceId'])

    def test_central_scope_identity_spoof_and_listener_isolation(self):
        f = self.fixture
        request = f.request(resource='other')
        status, body = uds(f.socket, '/capabilities', request)
        self.assertEqual('Denied', json.loads(body)['status'], (status, body))
        uds(f.socket, '/runs/' + request['executionId'] + '/close', {})
        status, _ = uds(f.socket, '/capabilities', f.request(originAgent='other'))
        self.assertEqual(400, status)
        connection = f.tls()
        try:
            connection.request('GET', '/node/v1/poll')
            response = connection.getresponse()
            self.assertEqual(200, response.status)
            self.assertIsNone(json.loads(response.read())['request'])
            connection.request('GET', '/health/live')
            response = connection.getresponse()
            self.assertIn(response.status, (403, 404))
            response.read()
        finally:
            connection.close()
        status, _ = uds(f.socket, '/node/v1/poll')
        self.assertIn(status, (403, 404))

    def test_revocation_is_checked_on_reused_connection(self):
        f = self.fixture
        connection = f.tls()
        try:
            connection.request('GET', '/node/v1/poll')
            response = connection.getresponse()
            self.assertEqual(200, response.status)
            response.read()
            private_json(f.central_policy, {'nodes': []})
            connection.request('GET', '/node/v1/poll')
            response = connection.getresponse()
            self.assertEqual(403, response.status)
            response.read()
        finally:
            connection.close()

    def test_tls_requires_client_identity_and_strict_bounded_results(self):
        f = self.fixture
        connection = f.tls(certificate=False)
        try:
            try:
                connection.request('GET', '/node/v1/poll')
                response = connection.getresponse()
                self.assertNotEqual(200, response.status)
                response.read()
            except (ssl.SSLError, http.client.RemoteDisconnected, ConnectionError):
                pass
        finally:
            connection.close()
        invalid_id = json.dumps({'protocol': 'herd-node-read/1', 'requestId': None,
                                'node': 'node-home', 'requestDigest': '0' * 64,
                                'status': 'denied', 'sample': None})
        for body in ['{"protocol":"x","protocol":"x"}', '{"unknown":true}', invalid_id, ' ' * 32769]:
            connection = f.tls()
            try:
                connection.request('POST', '/node/v1/result', body,
                                   {'Content-Type': 'application/json'})
                response = connection.getresponse()
                self.assertIn(response.status, (400, 403, 413))
                response.read()
            finally:
                connection.close()

    def test_incomplete_result_body_is_cancelled(self):
        connection = self.fixture.tls()
        connection.timeout = 5
        try:
            connection.putrequest('POST', '/node/v1/result')
            connection.putheader('Content-Length', '10')
            connection.endheaders()
            connection.send(b' ')
            started = time.monotonic()
            response = connection.getresponse()
            self.assertEqual(408, response.status)
            response.read()
            self.assertLess(time.monotonic() - started, 4.5)
        finally:
            connection.close()


if __name__ == '__main__':
    unittest.main()
