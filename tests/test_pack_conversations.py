"""Owned HTTP/UDS/native-MAF pack journey; no live source, GPU or service changes."""
import http.server
import json
import os
from pathlib import Path
import subprocess
import threading
import time
import unittest
import urllib.error
import urllib.request

from test_process_integration import Fixture, ROOT, DOTNET, uds


class PackModel(http.server.BaseHTTPRequestHandler):
    def log_message(self, *_):
        pass

    def do_POST(self):
        data = json.loads(self.rfile.read(int(self.headers['Content-Length'])))
        self.server.calls.append(data)
        text = json.dumps(data['messages'])
        message = dict(role='assistant', content='Owned fixture response.')
        if 'CHOICE_CASE' in text and '"choice"' not in text.replace('\\"', '"'):
            message = dict(role='assistant', content=None, tool_calls=[dict(id='fixture-choice', type='function',
                function=dict(name='AskUser', arguments=json.dumps(dict(question='Which fixture sensor?', options=['Window', 'Door']))))])
        elif 'operatorCorrections' in text:
            message['content'] = 'Corrected to the study; synthetic fixture, no live source read.'
        elif 'STEER_CASE' in text:
            self.server.started.set()
            self.server.release.wait(10)
            message['content'] = 'Original fixture answer before the correction. ' + 'x' * 300000
        elif 'FOLLOWUP_CASE' in text:
            message['content'] = 'Follow-up retained Window.' if 'Window' in text else 'CONTEXT_MISSING'
        elif 'CHOICE_CASE' in text:
            message['content'] = 'Chosen Window in the owned fixture; no real household reading.'
        elif 'LONG_CASE' in text:
            message['content'] = 'A retained long fixture answer. ' + 'x' * 300000
        value = dict(id='pack-owned', object='chat.completion', created=int(time.time()), model=data['model'],
            choices=[dict(index=0, message=message, finish_reason='tool_calls' if message.get('tool_calls') else 'stop')],
            usage=dict(prompt_tokens=20, completion_tokens=10, total_tokens=30))
        raw = json.dumps(value).encode()
        self.send_response(200)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(raw)))
        self.end_headers()
        try:
            self.wfile.write(raw)
        except (BrokenPipeError, ConnectionResetError):
            pass


class PackProcessJourney(unittest.TestCase):
    url = 'http://127.0.0.1:17640'

    def setUp(self):
        self.f = Fixture(operator=True)
        self.addCleanup(self.f.close)
        self.f.process.terminate()
        self.f.process.wait(8)
        self.model = http.server.ThreadingHTTPServer(('127.0.0.1', 0), PackModel)
        self.model.calls = []
        self.model.started, self.model.release = threading.Event(), threading.Event()
        self.addCleanup(self.model.server_close)
        self.addCleanup(self.model.shutdown)
        threading.Thread(target=self.model.serve_forever, daemon=True).start()
        self.path = Path(self.f.env['HERD_RUNTIME_CONFIG'])
        self.config = json.loads(self.path.read_text())
        self.config['principals'][0] = dict(uid=os.getuid(), name='owl', kind='agent', nodes=['bastion'], grants=[
            dict(capability='agents.consult', node='bastion', resource='specialists'),
            dict(capability='operator.questions.ask', node='bastion', resource='conversations')])
        self.config['pack'] = dict(enabled=True, firstResponder='owl', grants=[dict(sender='owl', recipient='hawk')], timeZone='Europe/Madrid', routinesEnabled=False)
        self.config['inferenceProfiles']['local']['endpoint'] = f'http://127.0.0.1:{self.model.server_port}/v1'
        self.path.write_text(json.dumps(self.config))
        self.start_gateway()
        self.worker = None
        self.addCleanup(self.stop_worker)

    def start_gateway(self):
        self.f.process = subprocess.Popen([DOTNET, str(ROOT/'src/Herd.ControlPlane/bin/Debug/net10.0/Herd.ControlPlane.dll')],
            env=self.f.env, stdout=self.f.log, stderr=subprocess.STDOUT)
        for _ in range(100):
            if self.f.process.poll() is not None:
                self.f.log.seek(0)
                self.fail(self.f.log.read())
            try:
                if uds(self.f.socket, '/health/live')[0] == 200:
                    return
            except OSError:
                pass
            time.sleep(.05)
        self.fail('Owned pack gateway unavailable')

    def start_worker(self):
        state = self.f.dir/'owl-state'
        state.mkdir(mode=0o700, exist_ok=True)
        self.worker = subprocess.Popen([DOTNET, str(ROOT/'src/Herd.AgentHost/bin/Debug/net10.0/Herd.AgentHost.dll'),
            '--agent', 'owl', '--pack-worker'], env={**self.f.env, 'HERD_AGENT_STATE':str(state)}, stdout=self.f.log, stderr=subprocess.STDOUT)

    def stop_worker(self):
        self.model.release.set()
        if self.worker and self.worker.poll() is None:
            self.worker.terminate()
            try:
                self.worker.wait(5)
            except subprocess.TimeoutExpired:
                self.worker.kill()
                self.worker.wait()

    def http(self, path, body=None, headers=None):
        request = urllib.request.Request(self.url + path, data=json.dumps(body).encode() if body is not None else None,
            headers={'Content-Type':'application/json', 'Origin':self.url, **(headers or {})})
        try:
            response = urllib.request.urlopen(request, timeout=5)
        except urllib.error.HTTPError as error:
            response = error
        with response:
            raw = response.read().decode()
            try:
                return response.status, json.loads(raw)
            except ValueError:
                return response.status, raw

    def wait(self, get, predicate):
        until = time.monotonic() + 20
        last = None
        while time.monotonic() < until:
            last = get()
            if predicate(last):
                return last
            if self.worker and self.worker.poll() is not None:
                self.f.log.seek(0)
                self.fail(self.f.log.read())
            time.sleep(.1)
        self.f.log.seek(0)
        self.fail(f'Owned condition not reached: {last!r}\n{self.f.log.read()}')

    def thread(self):
        status, thread = self.http('/operator/pack/threads', dict(title='Owned conversation', requestKey='fixture-thread'))
        self.assertEqual(200, status)
        return thread['id']

    def test_question_resume_followup_and_restart_keep_context(self):
        thread = self.thread()
        self.start_worker()
        status, turn = self.http(f'/operator/pack/threads/{thread}/messages', dict(message='CHOICE_CASE', requestKey='fixture-choice'))
        self.assertEqual(200, status)
        get = lambda: self.http(f'/operator/pack/threads/{thread}')[1]
        waiting = self.wait(get, lambda d: d['turns'][0]['status'] == 'waiting-user')
        self.assertEqual(1, len(self.model.calls), 'Waiting for a person kept calling inference')
        self.stop_worker()
        self.f.process.terminate()
        self.f.process.wait(8)
        self.start_gateway()
        self.start_worker()
        self.assertEqual('waiting-user', get()['turns'][0]['status'], 'Restart lost a checkpointed question')
        question = waiting['turns'][0]['question']
        command = dict(questionId=question['id'], answer='Window', requestKey='fixture-answer')
        self.assertEqual(200, self.http(f'/operator/pack/threads/{thread}/answers', command)[0])
        self.assertEqual(200, self.http(f'/operator/pack/threads/{thread}/answers', command)[0])
        complete = self.wait(get, lambda d: d['turns'][0]['status'] == 'completed')
        self.assertIn('Chosen Window', complete['turns'][0]['answer'])
        self.stop_worker()
        self.f.process.terminate()
        self.f.process.wait(8)
        self.start_gateway()
        self.start_worker()
        self.assertEqual(200, self.http(f'/operator/pack/threads/{thread}/messages', dict(message='FOLLOWUP_CASE', requestKey='fixture-followup'))[0])
        followed = self.wait(get, lambda d: d['turns'][-1]['status'] == 'completed')
        self.assertEqual('Follow-up retained Window.', followed['turns'][-1]['answer'])
        self.assertEqual(3, len(self.model.calls))
        self.assertEqual(90, followed['usage']['totalTokens'])

    def test_steering_is_applied_before_a_result_is_committed(self):
        thread = self.thread()
        self.start_worker()
        self.http(f'/operator/pack/threads/{thread}/messages', dict(message='STEER_CASE', requestKey='fixture-slow'))
        self.assertTrue(self.model.started.wait(10))
        self.assertEqual(200, self.http(f'/operator/pack/threads/{thread}/messages', dict(message='Use the study', requestKey='fixture-steer', busyAction='steer'))[0])
        self.model.release.set()
        detail = self.wait(lambda:self.http(f'/operator/pack/threads/{thread}')[1], lambda d:d['turns'][0]['status']=='completed')
        self.assertIn('Corrected to the study', detail['turns'][0]['answer'])
        self.assertEqual(2, len(self.model.calls))

    def test_transport_boundaries_and_public_assets(self):
        self.assertEqual(403, self.http('/pack/status')[0], 'TCP caller reached agent transport')
        self.assertEqual(403, uds(self.f.socket, '/operator/pack/threads')[0], 'Agent transport reached operator history')
        self.assertEqual(403, self.http('/operator/pack/threads', dict(title='Cross origin',requestKey='cross-origin'), {'Origin':'http://elsewhere.invalid'})[0])
        self.assertEqual(200, self.http('/operator/pack')[0])
        self.assertEqual(200, self.http('/operator/pack/app.js')[0])
        self.assertEqual(200, self.http('/operator/pack/tokens.css')[0])
        self.assertEqual(200, self.http('/operator/pack/markdown.js')[0])
        home = self.http('/')[1]
        self.assertIn('Talk to Owl, or choose a specialist', home)
        self.assertEqual(home, self.http('/operator/requests')[1], 'Old entry points must serve the same workspace.')
        for asset in ('workspace.js','agents.js','management.html','management.css'):
            self.assertEqual(200, self.http('/operator/pack/'+asset)[0], asset)
        for asset in ('/agent-icons.js', '/agent-icons.css', '/animal-icons/LICENSE.txt', '/animal-icons/owl.svg'):
            self.assertEqual(200, self.http(asset)[0], asset)
            self.assertEqual(403, uds(self.f.socket, asset)[0], 'Agent transport reached operator illustration assets')
        self.assertIn('<svg', self.http('/animal-icons/owl.svg')[1])
        self.assertEqual(404, self.http('/animal-icons/unknown.svg')[0])
        self.assertEqual(404, self.http('/animal-icons/sources.json')[0], 'The static route exposed a non-illustration file')
        self.assertEqual([], self.model.calls)

    def test_long_answer_is_retained_without_transport_truncation(self):
        thread = self.thread()
        self.start_worker()
        self.http(f'/operator/pack/threads/{thread}/messages', dict(message='LONG_CASE', requestKey='fixture-long'))
        detail = self.wait(lambda:self.http(f'/operator/pack/threads/{thread}')[1], lambda d:d['turns'][0]['status']=='completed')
        self.assertEqual('A retained long fixture answer. ' + 'x' * 300000,detail['turns'][0]['answer'])
        self.assertEqual(detail['turns'][0]['answer'],detail['thread']['messages'][-1]['text'])
