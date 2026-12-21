"""Trusted-LAN management, CSRF and agent/control-plane separation; no model calls."""
import http.client
import json
import unittest
from test_process_integration import Fixture, ROOT, uds


class OperatorConsole(unittest.TestCase):
    def test_brand_assets_are_packaged_and_operator_only(self):
        from test_process_integration import Model
        fixture = Fixture(operator=True)
        try:
            calls = Model.calls
            files = [('herd-mark.svg', 'herd-mark.svg', 'image/svg+xml'),
                     ('brand.css', 'brand.css', 'text/css'),
                     ('favicon.svg', 'favicon.svg', 'image/svg+xml'),
                     ('favicon-32.png', 'png/favicon-32.png', 'image/png'),
                     ('apple-touch-icon.png', 'png/apple-touch-icon.png', 'image/png')]
            for name, source, mime in files:
                path = '/operator/brand/' + name
                connection = http.client.HTTPConnection('127.0.0.1', 17640, timeout=5)
                connection.request('GET', path)
                response = connection.getresponse()
                self.assertEqual(200, response.status, path)
                self.assertEqual(mime, response.getheader('Content-Type').split(';')[0])
                self.assertEqual((ROOT / 'ui/brand' / source).read_bytes(), response.read())
                connection.close()
                self.assertEqual(403, uds(fixture.socket, path)[0], path)
            connection = http.client.HTTPConnection('127.0.0.1', 17640, timeout=5)
            connection.request('GET', '/operator/brand/build.mjs')
            response = connection.getresponse()
            self.assertEqual(404, response.status)
            response.read()
            connection.close()
            self.assertEqual(calls, Model.calls, 'Loading branding triggered inference')
        finally:
            fixture.close()

    def test_operator_telemetry_is_read_only_and_transport_scoped(self):
        from test_process_integration import Model
        fixture = Fixture(operator=True)
        def read(path, headers=None):
            connection = http.client.HTTPConnection('127.0.0.1', 17640, timeout=5)
            connection.request('GET', path, headers=headers or {})
            response = connection.getresponse()
            result = response.status, response.read().decode()
            connection.close()
            return result
        try:
            calls = Model.calls
            status, body = read('/operator/agents/suricata/telemetry')
            self.assertEqual(status, 200)
            snapshot = json.loads(body)
            self.assertEqual(snapshot['agent'], 'suricata')
            self.assertEqual(snapshot['runs'], [])
            self.assertEqual(snapshot['samples'], [])
            self.assertNotIn('grants', snapshot)
            self.assertNotIn('endpoint', body)
            self.assertNotIn('instructions', body)
            self.assertEqual(read('/operator/agents/not-an-agent/telemetry')[0], 404)
            self.assertEqual(read('/operator/agents/suricata/telemetry', {'Sec-Fetch-Site':'cross-site'})[0], 403)
            self.assertEqual(uds(fixture.socket, '/operator/agents/suricata/telemetry')[0], 403)
            self.assertEqual(Model.calls, calls, 'Inspecting telemetry started inference.')
        finally:
            fixture.close()

    def test_individual_library_is_operator_only_and_grants_no_authority(self):
        from test_process_integration import Model
        fixture = Fixture(operator=True)
        origin = 'http://127.0.0.1:17640'
        def request(route, value=None, headers=None):
            connection = http.client.HTTPConnection('127.0.0.1', 17640, timeout=5)
            connection.request('GET' if value is None else 'POST', route,
                None if value is None else json.dumps(value),
                {'Content-Type':'application/json', 'Origin':origin, **(headers or {})})
            response = connection.getresponse()
            result = response.status, json.loads(response.read() or 'null')
            connection.close()
            return result
        try:
            calls = Model.calls
            status, catalog = request('/operator/catalog')
            self.assertEqual(status, 200)
            self.assertTrue(any(entry['species']['id'] == 'suricata' for entry in catalog['species']))
            _, source = request('/operator/agents/suricata')
            document = source['document']
            document['manifest'] = document['manifest'].replace('suricata', 'suri')
            document['persona'] = {'displayName':'Suri', 'species':'suricata', 'profileId':'suricata',
                'profileVersion':1, 'personality':'Concise.', 'speciesPersonality':'Curious.'}
            status, saved = request('/operator/agents/suri', {'document':document, 'revision':'new'})
            self.assertEqual(status, 200)
            revision = saved['revision']
            _, saved = request('/operator/agents/suri')
            self.assertEqual(saved['persona']['displayName'], 'Suri')
            self.assertEqual(saved['grants'], [])
            self.assertTrue(saved['canArchive'])
            archive = {'revision':revision, 'archived':True}
            self.assertEqual(request('/operator/agents/suri/archive', archive, {'Origin':'https://evil.example'})[0], 403)
            self.assertEqual(uds(fixture.socket, '/operator/agents/suri/archive', archive)[0], 403)
            self.assertEqual(request('/operator/agents/suri/archive', archive)[0], 200)
            self.assertEqual(request('/operator/agents/suri', {'document':document, 'revision':revision})[0], 409)
            self.assertEqual(request('/operator/agents/suri/archive', {**archive, 'archived':False})[0], 200)
            self.assertEqual(request('/operator/agents/suricata/archive', {'revision':source['revision'], 'archived':True})[0], 409)
            profile = {'title':'Observer', 'document':document, 'expectedVersion':0}
            self.assertEqual(request('/operator/profiles/observer', profile)[0], 200)
            self.assertEqual(request('/operator/profiles/observer', profile)[0], 409)
            self.assertEqual(uds(fixture.socket, '/operator/profiles/observer', profile)[0], 403)
            species = {'revision':'new', 'species':{'id':'otter', 'name':'Otter', 'personality':'Playful.'}}
            self.assertEqual(request('/operator/species/otter', species)[0], 200)
            self.assertEqual(request('/operator/species/otter', species)[0], 409)
            self.assertEqual(request('/operator/species/otter', species, {'Sec-Fetch-Site':'cross-site'})[0], 403)
            self.assertEqual(uds(fixture.socket, '/operator/species/otter', species)[0], 403)
            self.assertEqual(request('/operator/species/wrong', species)[0], 400)
            self.assertEqual(Model.calls, calls, 'Catalog management started inference.')
            self.assertFalse(fixture.dir.joinpath('agents/suri').exists())
            self.assertTrue(fixture.dir.joinpath('catalog.db').exists())
        finally:
            fixture.close()

    def test_api_saturation_keeps_operator_pages_available(self):
        f = Fixture(operator=True)
        def request(route, headers=None):
            connection = http.client.HTTPConnection('127.0.0.1', 17640, timeout=5)
            connection.request('GET', route, headers=headers or {})
            response = connection.getresponse()
            result = response.status, response.read().decode(errors='replace'), dict(response.getheaders())
            connection.close()
            return result
        try:
            for _ in range(240):
                self.assertEqual(request('/operator/conversations/status')[0], 200)
            status, body, headers = request('/operator/conversations/status')
            self.assertEqual(status, 429)
            self.assertEqual(json.loads(body)['code'], 'operator-rate-limited')
            self.assertGreater(int(headers['Retry-After']), 0)
            assets = ['/?agent=hawk', '/operator/requests', '/operator/pack',
                          '/console.js', '/console.css', '/text-size.js', '/task-card.css',
                          '/operator/pack/app.js', '/operator/pack/live.js', '/operator/pack/app.css',
                          '/operator/pack/tokens.css', '/operator/pack/markdown.js',
                          '/operator/brand/herd-mark.svg', '/operator/brand/brand.css',
                          '/operator/brand/favicon.svg', '/operator/brand/favicon-32.png',
                          '/operator/brand/apple-touch-icon.png']
            for route in assets:
                status, body, _ = request(route)
                self.assertEqual(status, 200, route)
                self.assertTrue(body, route)
            # The asset allowance stays bounded and cannot reopen the API bucket.
            self.assertEqual(request('/operator/conversations/status')[0], 429)
            for _ in range(240 - len(assets)):
                self.assertEqual(request('/operator/pack')[0], 200)
            status, body, headers = request('/?agent=hawk', {'Accept':'text/html'})
            self.assertEqual(status, 429)
            self.assertIn('Wait', body)
            self.assertIn('reload', body)
            self.assertGreater(int(headers['Retry-After']), 0)
        finally:
            f.close()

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
