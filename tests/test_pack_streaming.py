"""Real gateway/MAF streaming with an owned, deliberately gated provider."""
import http.client
import json
import threading
import time
import unittest
import test_pack_conversations as existing


class StreamingModel(existing.PackModel):
    def do_POST(self):
        if self.path == '/interrupt':
            self.server.interrupt = True; self.server.release.set()
            self.send_response(204); self.end_headers(); return
        if self.path == '/release':
            self.server.release.set()
            self.send_response(204); self.end_headers(); return
        data = json.loads(self.rfile.read(int(self.headers['Content-Length'])))
        self.server.calls.append(data)
        self.send_response(200)
        self.send_header('Content-Type', 'text/event-stream')
        self.end_headers()

        def chunk(delta=None, finish=None, usage=None):
            value = dict(id='owned-stream', object='chat.completion.chunk', created=0, model=data['model'],
                choices=[] if usage else [dict(index=0, delta=delta or {}, finish_reason=finish)], usage=usage)
            self.wfile.write(('data: '+json.dumps(value)+'\n\n').encode()); self.wfile.flush()

        try:
            chunk(dict(role='assistant', reasoning_content='PRIVATE_REASONING_MUST_NOT_LEAK'))
            chunk(dict(content='Public streamed prefix. '))
            self.server.started.set()
            self.server.release.wait(20)
            if self.server.interrupt:
                return
            ask = getattr(self.server, 'tool_cycle', False) and 'Window' not in json.dumps(data['messages'])
            if ask:
                arguments=json.dumps(dict(question='Which fixture source?',options=['Window','Door']))
                chunk(dict(tool_calls=[dict(index=0,id='stream-question',type='function',function=dict(name='Ask',arguments=arguments[:20]))]))
                chunk(dict(tool_calls=[dict(index=0,function=dict(name='User',arguments=arguments[20:]))]))
            else:
                chunk(dict(content='LIVE_DONE: owned source only.'))
            chunk(finish='tool_calls' if ask else 'stop')
            chunk(usage=dict(prompt_tokens=20, completion_tokens=10, total_tokens=30))
            self.wfile.write(b'data: [DONE]\n\n'); self.wfile.flush()
        except (BrokenPipeError, ConnectionResetError):
            pass


class LivePackJourney(unittest.TestCase):
    def setUp(self):
        self.journey = existing.PackProcessJourney(methodName='runTest')
        self.addCleanup(self.journey.doCleanups)
        self.journey.setUp()
        self.journey.model.RequestHandlerClass = StreamingModel
        self.journey.model.interrupt = False

    def test_partial_text_precedes_final_answer_and_feed_disconnect_does_not_cancel(self):
        j = self.journey
        thread = j.thread(); j.start_worker()
        self.assertEqual(200, j.http(f'/operator/pack/threads/{thread}/messages',
            dict(message='LIVE_STREAM_CASE',requestKey='live-owned-request'))[0])
        get = lambda: j.http(f'/operator/pack/threads/{thread}')[1]
        self.assertTrue(j.model.started.wait(10))
        from test_process_integration import uds
        self.assertEqual(403,uds(j.f.socket,f'/operator/pack/threads/{thread}/events')[0])
        self.assertEqual(404,j.http('/operator/pack/threads/unknown/events')[0])
        live = j.wait(get,lambda d:any('Public streamed prefix' in c['text'] for c in d['cycles']))
        self.assertEqual('running', live['turns'][0]['status'])
        self.assertFalse(any(m['kind']=='answer' for m in live['thread']['messages']))
        self.assertNotIn('PRIVATE_REASONING',json.dumps(live))
        connection=http.client.HTTPConnection('127.0.0.1',17640,timeout=5)
        connection.request('GET',f'/operator/pack/threads/{thread}/events')
        response=connection.getresponse();self.assertEqual(200,response.status)
        self.assertIn('text/event-stream',response.getheader('Content-Type'))
        self.assertEqual(b'event: snapshot\n',response.readline())
        snapshot=json.loads(response.readline().decode().removeprefix('data: '))
        self.assertEqual(thread,snapshot['thread']['id'])
        connection.close()
        j.model.release.set()
        done=j.wait(get,lambda d:d['turns'][0]['status']=='completed')
        self.assertIn('LIVE_DONE',done['turns'][0]['answer'])
        self.assertEqual(1,len(j.model.calls));self.assertTrue(j.model.calls[0]['stream'])
        self.assertEqual(30,done['usage']['totalTokens'])
        self.assertNotIn('PRIVATE_REASONING',json.dumps(done))
        j.stop_worker();j.f.process.terminate();j.f.process.wait(8);j.start_gateway()
        self.assertIn('Public streamed prefix',get()['cycles'][0]['text'])

    def test_missing_terminal_marker_is_incomplete_and_quarantines(self):
        j=self.journey;j.model.interrupt=True
        thread=j.thread();j.start_worker()
        j.http(f'/operator/pack/threads/{thread}/messages',dict(message='LIVE_STREAM_CASE',requestKey='live-interrupted'))
        self.assertTrue(j.model.started.wait(10));j.model.release.set()
        get=lambda:j.http(f'/operator/pack/threads/{thread}')[1]
        done=j.wait(get,lambda d:d['turns'][0]['status'] in ['failed','uncertain'])
        self.assertEqual('interrupted',done['cycles'][0]['state'])
        self.assertIn('Public streamed prefix',done['cycles'][0]['text'])
        self.assertNotEqual('completed',done['turns'][0]['status'])
        from test_process_integration import uds
        ready=json.loads(uds(j.f.socket,'/health/ready')[1])
        self.assertEqual('quarantined',ready['inference'])

    def test_progress_storage_failure_cannot_prevent_durable_quarantine(self):
        from pathlib import Path
        j=self.journey;j.model.interrupt=True
        thread=j.thread();j.start_worker()
        j.http(f'/operator/pack/threads/{thread}/messages',dict(message='LIVE_STREAM_CASE',requestKey='live-history-fault'))
        self.assertTrue(j.model.started.wait(10))
        state=Path(j.config['stateDirectory'])
        progress=state/'pack-model-progress.json'
        progress.unlink();progress.mkdir()
        j.model.release.set()
        j.wait(lambda:j.http(f'/operator/pack/threads/{thread}')[1],lambda d:d['turns'][0]['status'] in ['failed','uncertain'])
        quarantine=state/'inference-quarantine.json'
        self.assertTrue(quarantine.is_file(),'Progress persistence prevented the critical quarantine write')
        self.assertTrue(json.loads(quarantine.read_text()))
