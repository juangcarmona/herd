"""Trusted-LAN management, CSRF and agent/control-plane separation; no model calls."""
import http.client
import json
import unittest
from test_process_integration import Fixture, uds


class OperatorConsole(unittest.TestCase):
    def test_operator_flow_and_transport_boundaries(self):
        f = Fixture(operator=True)
        origin = 'http://127.0.0.1:17640'
        def request(route, value=None, headers=None):
            c = http.client.HTTPConnection('127.0.0.1', 17640, timeout=5)
            c.request('GET' if value is None else 'POST', route,
                      json.dumps(value) if value is not None else None,
                      {'Content-Type':'application/json','Origin':origin, **(headers or {})})
            r = c.getresponse(); result = r.status, r.read().decode(); c.close(); return result
        try:
            self.assertEqual(request('/')[0], 200)
            self.assertEqual(request('/console.js')[0], 200)
            self.assertEqual(request('/console.css')[0], 200)
            self.assertEqual(request('/text-size.js')[0], 200)
            status, text = request('/operator/conversations/status')
            self.assertEqual(status, 200)
            self.assertEqual(json.loads(text), {'enabled': False, 'ready': False, 'code': 'collaboration-disabled'})
            self.assertEqual(uds(f.socket, '/operator/conversations/status')[0], 403)
            self.assertEqual(uds(f.socket, '/text-size.js')[0], 403)
            self.assertEqual(request('/', headers={'Sec-Fetch-Site':'cross-site','Sec-Fetch-Mode':'navigate'})[0], 200)
            self.assertEqual(request('/operator/catalog', headers={'Sec-Fetch-Site':'cross-site','Sec-Fetch-Mode':'navigate'})[0], 403)
            self.assertEqual(request('/operator/catalog', headers={'Host':'evil.example:17640'})[0], 403)
            self.assertEqual(request('/runs', {'eventId':'tcp-identity-bypass'})[0], 403)
            self.assertEqual(uds(f.socket, '/operator/catalog')[0], 403)
            self.assertEqual(uds(f.socket, '/operator/validate', {'name':None,'document':None})[0], 403)
            _, text = request('/operator/agents/suricata'); original = json.loads(text)
            document = original['document']
            document = {**document,'manifest':document['manifest'].replace('suricata','falcon')}
            valid = {'name':'falcon','document':document}
            self.assertTrue(json.loads(request('/operator/validate', valid)[1])['valid'])
            self.assertEqual(request('/operator/validate', valid, {'Origin':'https://evil.example'})[0], 403)
            self.assertEqual(request('/operator/validate', valid, {'Sec-Fetch-Site':'cross-site'})[0], 403)
            self.assertEqual(request('/operator/validate', {'name':None,'document':None})[0], 200)
            invalid = {**document,'manifest':'{ invalid'}
            self.assertEqual(request('/operator/agents/falcon', {'revision':'new','document':invalid})[0], 422)
            status, text = request('/operator/agents/falcon', {'revision':'new','document':document})
            self.assertEqual(status, 200); revision = json.loads(text)['revision']
            self.assertEqual(request('/operator/agents/falcon', {'revision':'new','document':document})[0], 409)
            self.assertEqual(request('/operator/agents/falcon/activate', {'revision':revision})[0], 403)
            _, text = request('/operator/agents/falcon'); saved = json.loads(text)
            self.assertEqual(saved['document'], document); self.assertEqual(saved['grants'], [])
            self.assertEqual(saved['activeRevision'], 'new')
            self.assertEqual({e['name'] for e in json.loads(uds(f.socket, '/roster')[1])}, {'suricata','hawk','spider','shepherd'})
            self.assertFalse(f.dir.joinpath('agents/falcon').exists())
        finally: f.close()
