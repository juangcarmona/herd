#!/usr/bin/env python3
"""Two kernel UIDs, native MAF, owned HA and restart/revocation. No live changes."""
import json
import os
from pathlib import Path
import subprocess
import sys
import threading
import time
import uuid
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import verify_collaboration as isolated

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'tests'))
import test_household_connection_browser as owned


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *_):
        return None


class PackModel(BaseHTTPRequestHandler):
    calls = []
    real_model = False

    def log_message(self, *_):
        pass

    def do_POST(self):
        data = json.loads(self.rfile.read(int(self.headers['Content-Length'])))
        type(self).calls.append(data)
        if self.real_model:
            if len(self.calls) > 6:
                self.send_error(429, 'Owned six-request smoke boundary reached')
                return
            data['model']='qwen4-ninfer'
            request=urllib.request.Request('http://127.0.0.1:12415/v1/chat/completions',
                data=json.dumps(data).encode(),headers={'Content-Type':'application/json'})
            opener=urllib.request.build_opener(urllib.request.ProxyHandler({}),NoRedirect())
            with opener.open(request,timeout=120) as response:
                raw=response.read(8*1024*1024+1)
            assert len(raw)<=8*1024*1024
            self.send_response(200)
            self.send_header('Content-Type','application/json')
            self.send_header('Content-Length',str(len(raw)))
            self.end_headers();self.wfile.write(raw)
            return
        messages = data['messages']
        text = json.dumps(messages)
        tools = {tool['function']['name'] for tool in data.get('tools',[])}
        results = [m for m in messages if m['role']=='tool']
        message = dict(role='assistant',content='Owned specialist reading: sensor.fixture = 21.4 C. No physical household was read.')
        def call(name, arguments):
            return dict(role='assistant',content=None,tool_calls=[dict(id='owned-'+uuid.uuid4().hex,type='function',
                function=dict(name=name,arguments=json.dumps(arguments)))])
        if 'ConsultAgent' in tools:
            if not results:
                message=call('ConsultAgent',dict(specialist='shepherd',question='ASK_CHILD: read only sensor.fixture from node-home'))
            else:
                assert '21.4' in text or 'unavailable' in text
                message['content']='Owl attributes this owned result to Shepherd: '+('21.4 C.' if '21.4' in text else 'source unavailable.')
        elif 'AskUser' in tools and 'ASK_CHILD' in text and '"choice"' not in text.replace('\\"','"'):
            message=call('AskUser',dict(question='Which owned sensor?',options=['Fixture','Other']))
        elif not results:
            message=call('ReadHomeEntityState',dict(node='node-home',entityId='sensor.fixture'))
        elif 'ReportRoutine' in tools and not any('owned-ReportRoutine'==m.get('tool_call_id') for m in messages):
            message=call('ReportRoutine',dict(outcome='news',summary='Owned source checked.'))
            message['tool_calls'][0]['id']='owned-ReportRoutine'
        elif 'unavailable' in text:
            message['content']='Owned source unavailable after revocation; no current temperature is established.'
        value=dict(id='owned-pack',object='chat.completion',created=int(time.time()),model=data['model'],
            choices=[dict(index=0,message=message,finish_reason='tool_calls' if message.get('tool_calls') else 'stop')],
            usage=dict(prompt_tokens=20,completion_tokens=10,total_tokens=30))
        raw=json.dumps(value).encode()
        self.send_response(200)
        self.send_header('Content-Type','application/json')
        self.send_header('Content-Length',str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)


def main():
    options=set(sys.argv[1:])
    real_model='--real-model' in options
    missing_credential='--missing-credential' in options
    if options-{'--real-model','--missing-credential'} or missing_credential and not real_model:
        raise SystemExit('Usage: verify_pack.py [--real-model [--missing-credential]] (six upstream requests maximum)')
    PackModel.real_model=real_model
    fixture=isolated.CollaborationFixture()
    source=model=None
    try:
        fixture.start()
        # Reuse only the freshly built owned image and its cleanup machinery.
        for name,_ in fixture.owned:
            isolated.docker('rm','-f',name)
        fixture.process.terminate()
        fixture.process.wait(8)
        model=ThreadingHTTPServer(('127.0.0.1',0),PackModel)
        source=ThreadingHTTPServer(('127.0.0.1',0),owned.OwnedHA)
        source.calls,source.authorized,source.fail_revoke=[],True,False
        for server in (source,model):
            threading.Thread(target=server.serve_forever,daemon=True).start()
        path=fixture.dir/'runtime.json'
        config=json.loads(path.read_text())
        agents=Path(config['agentsDirectory'])
        shepherd=agents/'shepherd/agent.json'
        definition=json.loads(shepherd.read_text())
        definition['requestedCapabilities']=['homeassistant.state.read','operator.questions.ask']
        definition['budgets'].update(maxRunsPerHour=120,maxReservedTokensPerRun=200000)
        shepherd.write_text(json.dumps(definition))
        config['skillCatalogFile']=str(ROOT/'.state/runtime-skills.json')
        config['principals'] += [dict(uid=62102,name='owl',kind='agent',nodes=['bastion'],grants=[
            dict(capability='agents.consult',node='bastion',resource='specialists'),
            dict(capability='operator.questions.ask',node='bastion',resource='conversations')]),
            dict(uid=62004,name='shepherd',kind='agent',nodes=['bastion','node-home'],grants=[
                dict(capability='homeassistant.state.read',node='node-home',resource='entities'),
                dict(capability='operator.questions.ask',node='bastion',resource='conversations')])]
        config['pack']=dict(enabled=True,firstResponder='owl',grants=[dict(sender='owl',recipient='shepherd')],timeZone='Europe/Madrid',routinesEnabled=True)
        config['homeAssistant']={'node-home':dict(endpoint=f'http://127.0.0.1:{source.server_port}/',tokenEnvironment='HERD_PACK_FIXTURE_HA_TOKEN',entityIds=['sensor.fixture'])}
        if missing_credential:
            config['homeAssistant']['node-home'].update(tokenEnvironment=None,credentialFile=str(fixture.dir/'absent-credential'/'tokens.json'))
        config['inferenceProfiles']['local']['endpoint']=f'http://127.0.0.1:{model.server_port}/v1'
        path.write_text(json.dumps(config))
        fixture.env['HERD_PACK_FIXTURE_HA_TOKEN']='synthetic-browser-access'
        fixture.start_gateway()
        for role,uid in [('owl',62102),('shepherd',62004)]:
            name='herd-pack-'+role+'-'+uuid.uuid4().hex[:8]
            volume=name+'-state'
            fixture.owned.append((name,volume))
            isolated.docker('run','-d','--name',name,'--user',f'{uid}:1003','--group-add',str(os.getgid()),'--read-only',
                '--cap-drop=ALL','--security-opt=no-new-privileges','--memory=768m','--pids-limit=128',
                '-v',f'{fixture.socket.parent}:/run/herd:ro','-v',f'{volume}:/state',fixture.image,role)
        for role in ('owl','shepherd'):
            status,raw=fixture.agent_request(role,'/agent',forged=True)
            assert status==200 and json.loads(raw)['definition']['name']==role
            assert fixture.agent_request(role,'/operator/pack')[0]==403
        assert fixture.agent_request('owl','/agent',uid=62099)[0]==403
        status,thread=isolated.http('/operator/pack/threads',dict(title='Owned two-agent qualification',requestKey='owned-thread'))
        assert status==200
        identifier=thread['id']
        question=('Ask Shepherd to read the current state of the explicitly selected sensor.fixture on node-home. '
            'This is an owned test fixture, not a physical household. Attribute its result and source.' if real_model else
            'ASK_CHILD: consult Shepherd about the owned sensor')
        status,turn=isolated.http(f'/operator/pack/threads/{identifier}/messages',dict(message=question,requestKey='owned-consult'))
        assert status==200
        get=lambda:isolated.http(f'/operator/pack/threads/{identifier}')[1]
        if not real_model:
            waiting=isolated.wait_for(get,lambda d:any(t['status']=='waiting-user' for t in d['turns']))
            child=next(t for t in waiting['turns'] if t['parentId'])
            assert fixture.agent_request('owl','/pack/complete',dict(turnId=child['id'],claimId=child['claimId'],answer='Forged parent response'))[0]==403
            count=len(PackModel.calls)
            time.sleep(2)
            assert len(PackModel.calls)==count,'A parked question kept using inference'
            # A question and waiting parent remain resumable across a gateway restart.
            isolated.wait_for(get,lambda d:d['turns'][0]['status']=='waiting-specialist')
            fixture.process.terminate();fixture.process.wait(8);fixture.start_gateway()
            assert isolated.http(f'/operator/pack/threads/{identifier}/answers',dict(questionId=child['question']['id'],answer='Fixture',requestKey='owned-choice'))[0]==200
        done=isolated.wait_for(get,lambda d:d['turns'][0]['status']=='completed',seconds=180 if real_model else 90)
        assert any(m['agent']=='shepherd' and m['kind']=='answer' for m in done['thread']['messages'])
        if missing_credential:
            assert source.calls==[], 'Missing credentials contacted the provider or fell back to the environment'
            assert any(m['role']=='tool' and 'household-credential-unavailable' in json.dumps(m)
                for call in PackModel.calls for m in call['messages']), 'Native MAF did not receive the credential diagnosis'
            assert any(word in done['turns'][0]['answer'].lower() for word in ('authoriz','authoris','autoriz','credential','sign in','login')), 'Interlocutor did not explain the authorization requirement'
            receipt=ROOT/'.state/pack-missing-credential-real.json'
            receipt.write_text(json.dumps(dict(source='owned fixture only',providerRequests=0,modelRequests=len(PackModel.calls),
                answers=[dict(agent=t['agent'],answer=t['answer']) for t in done['turns']]),indent=2))
            receipt.chmod(0o600)
            print(f'PASS real Qwen4 Owl–Shepherd missing-credential diagnosis: {len(PackModel.calls)}/6 model requests, zero provider requests; private receipt {receipt}')
            return
        assert source.calls==['/api/states/sensor.fixture'], source.calls
        # A new direct specialist turn must observe provider-side withdrawal.
        source.authorized=False
        before_revocation=len(PackModel.calls)
        status,revoked=isolated.http(f'/operator/pack/threads/{identifier}/messages',dict(message='Read sensor.fixture again after owned revocation',agent='shepherd',requestKey='owned-revoked'))
        assert status==200
        after=isolated.wait_for(get,lambda d:d['turns'][-1]['status']=='completed',seconds=180 if real_model else 90)
        if not real_model:
            assert 'unavailable' in after['turns'][-1]['answer'] and '21.4' not in after['turns'][-1]['answer']
        assert len(source.calls)==2
        assert '21.4' not in (fixture.dir/'control/receipts.json').read_text()
        assert any(m['role']=='tool' and 'household-authorization-required' in json.dumps(m)
            for call in PackModel.calls[before_revocation:] for m in call['messages']), 'Fresh denial did not reach native MAF'
        if not real_model:
            status,routine=isolated.http(f'/operator/pack/threads/{identifier}/routines',dict(
                name='Owned source watch',prompt='Read only sensor.fixture and report its availability.',agent='shepherd',
                timeZone='Europe/Madrid',localTime='23:59',days=[0,1,2,3,4,5,6],confirmed=True))
            assert status==200
            for occurrence in range(3):
                status,_=isolated.http(f'/operator/pack/threads/{identifier}/routines/{routine["id"]}/run',dict(requestKey=f'owned-routine-{occurrence}'))
                assert status==200
                outcome=isolated.wait_for(get,lambda d:d['turns'][-1]['status']=='completed')
                assert outcome['turns'][-1]['outcome']=='unavailable', 'Failed source became no-news or news'
            assert get()['routines'][0]['paused'], 'Repeated unavailable occurrences did not pause the routine'
        for role in ('owl','shepherd'):
            name=next(name for name,_ in fixture.owned if name.startswith('herd-pack-'+role+'-'))
            assert 'HERD_PACK_FIXTURE_HA_TOKEN' not in isolated.docker('exec',name,'env')
        print('PASS two isolated kernel UIDs: Owl consult, attributed owned-source read, provider revocation and fresh denial; '+
            (f'real Qwen4, {len(PackModel.calls)}/6 model requests, no physical household.' if real_model else 'specialist clarification and parked restart; no live source/GPU.'))
    except Exception:
        print('Owned source calls: '+json.dumps(source.calls if source else []),file=sys.stderr)
        print('Owned model tool responses: '+json.dumps([m.get('content') for call in PackModel.calls for m in call['messages'] if m['role']=='tool']),file=sys.stderr)
        fixture.log.flush()
        fixture.log.seek(0)
        print(fixture.log.read()[-12000:], file=sys.stderr)
        raise
    finally:
        for server in (source,model):
            if server:server.shutdown();server.server_close()
        fixture.close()


if __name__=='__main__':
    main()
