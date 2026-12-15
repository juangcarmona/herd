"""Private browser OAuth against owned HA, through the actual gateway operator boundary."""
import http.server
import json
from pathlib import Path
import sys
import threading
import unittest
import urllib.error
import urllib.parse
import urllib.request

import test_pack_conversations as owned_pack


class OwnedHA(http.server.BaseHTTPRequestHandler):
    def log_message(self, *_):
        pass

    def reply(self, value=None, status=200):
        raw = json.dumps(value).encode() if value is not None else b''
        self.send_response(status)
        self.send_header('Content-Type','application/json')
        self.send_header('Content-Length', str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def do_POST(self):
        self.server.calls.append(self.path)
        fields = urllib.parse.parse_qs(self.rfile.read(int(self.headers['Content-Length'])).decode())
        if self.path == '/auth/token' and fields.get('code') == ['owned-code']:
            self.server.authorized = True
            self.reply(dict(access_token='synthetic-browser-access', refresh_token='synthetic-browser-refresh',
                expires_in=1800, token_type='Bearer', ha_auth_provider='owned-fixture'))
        elif self.path == '/auth/revoke' and fields.get('token') == ['synthetic-browser-refresh']:
            if self.server.fail_revoke:
                self.reply(dict(error='owned revoke failure'), 500)
            else:
                self.server.authorized = False
                self.reply()
        else:
            self.reply(dict(error='owned rejection'), 400)

    def do_GET(self):
        self.server.calls.append(self.path)
        if self.path == '/api/states/sensor.fixture' and self.server.authorized and self.headers.get('Authorization') == 'Bearer synthetic-browser-access':
            self.reply(dict(entity_id='sensor.fixture', state='21.4', attributes=dict(device_class='temperature', unit_of_measurement='°C')))
        else:
            self.reply(dict(error='owned unauthorized state'),401)


class ConnectionBrowserJourney(unittest.TestCase):
    def setUp(self):
        self.owned = owned_pack.PackProcessJourney()
        self.owned.setUp()
        self.addCleanup(self.owned.doCleanups)
        self.owned.f.process.terminate()
        self.owned.f.process.wait(8)
        self.source = http.server.ThreadingHTTPServer(('127.0.0.1',0), OwnedHA)
        self.source.calls, self.source.authorized, self.source.fail_revoke = [], False, False
        self.addCleanup(self.source.server_close)
        self.addCleanup(self.source.shutdown)
        threading.Thread(target=self.source.serve_forever,daemon=True).start()
        self.private = self.owned.f.dir/'private-ha'
        self.tokens = self.private/'tokens.json'
        self.owned.config['homeAssistant'] = {'node-home':dict(endpoint=f'http://127.0.0.1:{self.source.server_port}/',
            tokenEnvironment=None, entityIds=['sensor.fixture'], credentialFile=str(self.tokens))}
        principal = next(p for p in self.owned.config['principals'] if p['name']=='shepherd')
        for capability in ('homeassistant.sensors.find','homeassistant.state.read'):
            principal['grants'].append(dict(capability=capability,node='node-home',resource='entities'))
        agentpath = Path(self.owned.config['agentsDirectory'])/'shepherd/agent.json'
        agent = json.loads(agentpath.read_text())
        agent['requestedCapabilities'] += ['homeassistant.sensors.find','homeassistant.state.read']
        agentpath.write_text(json.dumps(agent))
        self.owned.path.write_text(json.dumps(self.owned.config))
        self.owned.start_gateway()
        class NoRedirect(urllib.request.HTTPRedirectHandler):
            def redirect_request(self,*_):
                return None
        self.opener = urllib.request.build_opener(urllib.request.ProxyHandler({}),NoRedirect())

    def call(self,path,body=None,headers=None):
        request = urllib.request.Request(self.owned.url+path,data=json.dumps(body).encode() if body is not None else None,
            headers={'Content-Type':'application/json','Origin':self.owned.url,**(headers or {})})
        try:
            response = self.opener.open(request,timeout=10)
        except urllib.error.HTTPError as error:
            response=error
        with response:
            raw=response.read().decode()
            try: value=json.loads(raw)
            except ValueError: value=raw
            return response.status,value,response.headers

    def begin(self):
        status,value,headers=self.call('/operator/connections/homeassistant/node-home/authorize',{})
        self.assertEqual(200,status,value)
        self.cookie=headers['Set-Cookie'].split(';')[0]
        fields=urllib.parse.parse_qs(urllib.parse.urlsplit(value['url']).query)
        self.assertEqual([self.owned.url+'/operator/connections/homeassistant/callback'],fields['redirect_uri'])
        self.assertEqual([self.owned.url+'/'],fields['client_id'])
        return '/operator/connections/homeassistant/callback?'+urllib.parse.urlencode(dict(state=fields['state'][0],code='owned-code'))

    def finish(self,callback):
        return self.call(callback,headers={'Cookie':self.cookie,'Sec-Fetch-Site':'cross-site','Sec-Fetch-Mode':'navigate'})

    def test_mobile_authorization_scoped_verification_and_real_fixture_revocation(self):
        callback=self.begin()
        self.assertEqual([],self.source.calls)
        self.assertEqual(302,self.finish(callback)[0])
        self.assertEqual(['/auth/token'],self.source.calls,'Login alone performed a source reading')
        self.assertEqual(400,self.finish(callback)[0],'OAuth callback was replayed')
        self.assertEqual(0o700,self.private.stat().st_mode & 0o777)
        self.assertEqual(0o600,self.tokens.stat().st_mode & 0o777)
        status,cards,_=self.call('/operator/connections')
        self.assertEqual(200,status)
        self.assertTrue(cards[0]['credentialPresent'])
        self.assertIsNone(cards[0]['lastVerifiedAt'])
        self.assertNotIn('synthetic-browser',json.dumps(cards))
        status,result,_=self.call('/operator/connections/homeassistant/node-home/verify',{})
        self.assertEqual(200,status)
        self.assertEqual('verified',result['status'])
        self.assertIn('/api/states/sensor.fixture',self.source.calls)
        status,revoked,_=self.call('/operator/connections/homeassistant/node-home/revoke',{})
        self.assertEqual(200,status)
        self.assertTrue(revoked['providerAcknowledged'])
        self.assertTrue(revoked['credentialRemoved'])
        self.assertFalse(revoked['freshShepherdReadVerified'])
        self.assertFalse(self.tokens.exists())
        after=len(self.source.calls)
        status,result,_=self.call('/operator/connections/homeassistant/node-home/verify',{})
        self.assertEqual('unavailable',result['status'])
        self.assertEqual(after,len(self.source.calls),'Deleted credentials still caused an authenticated source request')
        self.owned.f.log.flush()
        self.owned.f.log.seek(0)
        logs=self.owned.f.log.read()
        for secret in ('owned-code','synthetic-browser-access','synthetic-browser-refresh'):
            self.assertNotIn(secret,logs,'OAuth material leaked through framework logs')
        self.assertEqual([],self.owned.model.calls,'Connection management invoked inference')

    def test_foreign_browser_wrong_state_and_csrf_never_exchange_a_code(self):
        callback=self.begin()
        self.assertEqual(400,self.call(callback)[0])
        self.assertEqual(400,self.finish(callback.replace('state=','state=bad-'))[0])
        self.assertEqual(403,self.call('/operator/connections/homeassistant/node-home/authorize',{}, {'Origin':'http://elsewhere.invalid'})[0])
        self.assertEqual([],self.source.calls)
        self.assertFalse(self.tokens.exists())

    def test_revoke_failure_preserves_private_recovery_material(self):
        self.assertEqual(302,self.finish(self.begin())[0])
        self.source.fail_revoke=True
        self.assertEqual(502,self.call('/operator/connections/homeassistant/node-home/revoke',{})[0])
        self.assertTrue(self.tokens.exists())
        self.assertEqual('verified',self.call('/operator/connections/homeassistant/node-home/verify',{})[1]['status'])

    def test_unknown_source_and_missing_domus_consent_are_explicit(self):
        self.assertEqual(200,self.call('/operator/pack',headers={'Sec-Fetch-Site':'cross-site','Sec-Fetch-Mode':'navigate'})[0])
        self.assertEqual(403,self.call('/operator/connections',headers={'Sec-Fetch-Site':'cross-site','Sec-Fetch-Mode':'cors'})[0])
        self.assertEqual(409,self.call('/operator/connections/homeassistant/unknown/authorize',{})[0])
        self.assertEqual(409,self.call('/operator/connections/domusmind/verify',{})[0])
        cards=self.call('/operator/connections')[1]
        self.assertFalse(cards[1]['configured'])
        self.assertFalse(cards[1]['credentialPresent'])
        self.assertIn('adult',cards[1]['state'].lower())
        self.assertEqual([],self.source.calls)
