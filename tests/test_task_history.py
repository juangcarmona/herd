"""Public task history is durable operator data, not telemetry or an inference trigger."""
import http.client
import json
import subprocess
import unittest
from test_process_integration import Fixture, Model, DOTNET, ROOT, uds


class TaskHistoryIntegration(unittest.TestCase):
    def test_operator_history_without_collaboration_and_restart(self):
        fixture = Fixture(operator=True)
        def operator(path, headers=None):
            connection = http.client.HTTPConnection('127.0.0.1', 17640, timeout=5)
            connection.request('GET', path, headers=headers or {})
            response = connection.getresponse()
            result = response.status, response.read().decode()
            connection.close()
            return result
        try:
            before = Model.calls
            status, body = operator('/operator/tasks')
            self.assertEqual(status, 200)
            self.assertEqual(json.loads(body)['items'], [])
            self.assertEqual(operator('/operator/tasks', {'Sec-Fetch-Site': 'cross-site'})[0], 403)
            self.assertEqual(uds(fixture.socket, '/operator/tasks')[0], 403)
            _, body = uds(fixture.socket, '/runs', {'eventId': 'task-history-process'})
            ticket = json.loads(body)['executionId']
            question = 'Synthetic public history question'
            self.assertEqual(uds(fixture.socket, '/tasks/'+ticket, {'question': question, 'agent': 'spider'})[0], 400)
            self.assertEqual(uds(fixture.socket, '/tasks/'+ticket, {'question': question, 'requestKey': 'fixture-browser'})[0], 200)
            status, body = operator('/operator/tasks')
            item = json.loads(body)['items'][0]
            self.assertEqual((item['id'], item['kind'], item['agent'], item['requestKey']), (ticket, 'individual', 'suricata', 'fixture-browser'))
            self.assertNotIn('answer', item)
            answer = '| Room | Reading |\n| --- | --- |\n| Example | Unknown |\n<img onerror=alert(1)>'
            self.assertEqual(uds(fixture.socket, '/tasks/'+ticket+'/result', {'status': 'returned', 'answer': answer})[0], 200)
            self.assertEqual(uds(fixture.socket, '/tasks/'+ticket+'/result', {'status': 'returned', 'answer': 'replacement'})[0], 429)
            _, body = operator('/operator/tasks/'+ticket)
            task = json.loads(body)
            self.assertEqual((task['question'], task['answer'], task['status']), (question, answer, 'returned'))
            self.assertIsNone(task['usage']['actualTokens'])
            _, telemetry = uds(fixture.socket, '/telemetry')
            self.assertNotIn(question, telemetry)
            self.assertNotIn(answer, telemetry)
            uds(fixture.socket, '/runs/'+ticket+'/close', {})
            fixture.process.terminate(); fixture.process.wait(timeout=10)
            fixture.process = subprocess.Popen([DOTNET, str(ROOT/'src/Herd.ControlPlane/bin/Debug/net10.0/Herd.ControlPlane.dll')], env=fixture.env, stdout=fixture.log, stderr=subprocess.STDOUT)
            import time
            for _ in range(100):
                try:
                    status, body = operator('/operator/tasks/'+ticket)
                    if status == 200:
                        break
                except OSError:
                    pass
                time.sleep(.05)
            self.assertEqual(json.loads(body)['answer'], answer)
            self.assertEqual(Model.calls, before, 'History operations triggered inference.')
        finally:
            fixture.close()
