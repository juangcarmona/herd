#!/usr/bin/env python3
"""Exercise the four initial containers and a dynamically defined animal without GPU calls."""
import concurrent.futures
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time
import urllib.request
import uuid

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'tests'))
from test_process_integration import Fixture, Model, uds, DOTNET

def docker(*args):
    return subprocess.check_output(['docker', *args], text=True).strip()

def http(url, payload=None):
    request = urllib.request.Request(url, data=json.dumps(payload).encode() if payload is not None else None,
                                     headers={'Content-Type':'application/json'})
    with urllib.request.urlopen(request, timeout=40) as response:
        return json.load(response)

f = Fixture()
owned = []
include_dolphin = os.environ.get('HERD_VERIFY_DOLPHIN') == '1'
try:
    f.process.terminate(); f.process.wait(8)
    f.socket.unlink(missing_ok=True)
    folder = f.dir/'socket'; folder.mkdir(); os.chown(folder,-1,1003); folder.chmod(0o2755)
    f.dir.chmod(0o755)
    f.socket = folder/'gateway.sock'
    cfgpath = Path(f.env['HERD_RUNTIME_CONFIG']); config = json.loads(cfgpath.read_text())
    config['socketPath'] = str(f.socket)
    config['principals'] = json.loads((ROOT/'config/runtime.example.json').read_text())['principals']
    config['principals'].append(dict(uid=os.getuid(),name='operator',kind='operator',grants=[],nodes=['bastion']))
    if include_dolphin:
        config['principals'].append(dict(uid=62101,name='dolphin',kind='agent',grants=[dict(capability='ai.news.read',node='bastion',resource='ai-news')],nodes=['bastion']))
        snapshot=f.dir/'dolphin-snapshot.json'
        snapshot.write_text(json.dumps(dict(observedAt=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),articles=[dict(id='a'*20,title='Synthetic agent research')])))
        config['aiNewsFile']=str(snapshot)
    # A new animal uses the same durable operator catalog as Aspire, with no grants.
    document=json.loads((f.dir/'agents/suricata/agent.json').read_text())
    document['name']='falcon';document['budgets']['maxReservedTokensPerRun']=200000
    entry=dict(name='falcon',uid=62100,port=17645,document=dict(manifest=json.dumps(document),instructions='Inspect evidence only through granted capabilities. Report unavailable access.'))
    catalog=f.dir/'catalog.json';catalog.write_text(json.dumps(dict(active={'falcon':entry},drafts={})))
    f.env['HERD_AGENT_CATALOG']=str(catalog)
    cfgpath.write_text(json.dumps(config))
    f.process = subprocess.Popen([DOTNET,str(ROOT/'.state/package/control-plane/Herd.ControlPlane.dll')],env=f.env,stdout=f.log,stderr=subprocess.STDOUT)
    for _ in range(100):
        try:
            if uds(f.socket,'/health/ready')[0] == 200: break
        except OSError: pass
        time.sleep(.1)
    else: raise RuntimeError('Gateway startup failed')
    endpoints = []
    roles=['suricata','hawk','spider','shepherd','falcon']
    uids=[62001,62002,62003,62004,62100]
    if include_dolphin:
        roles.append('dolphin');uids.append(62101)
    for role,uid in zip(roles,uids):
        name = 'herd-test-'+role+'-'+uuid.uuid4().hex[:8]; volume = name+'-state';owned.append((name,volume))
        docker('run','-d','--name',name,'--user',f'{uid}:1003','--read-only','--cap-drop=ALL',
               '--security-opt=no-new-privileges','--memory=768m','--memory-swap=768m','--cpus=1','--pids-limit=128',
               '-p','127.0.0.1::8080','-v',f'{folder}:/run/herd:ro','-v',f'{volume}:/state',os.environ.get('HERD_VERIFY_IMAGE','herd-agent:local'),role)
        details=json.loads(docker('inspect',name))[0]
        port=details['NetworkSettings']['Ports']['8080/tcp'][0]['HostPort'];url='http://127.0.0.1:'+port
        for _ in range(150):
            try:
                value=http(url+'/api/agent');assert value['name']==role;break
            except (OSError,ValueError):time.sleep(.1)
        else: raise RuntimeError('Container not ready: '+role+' '+docker('logs',name))
        assert http(url+'/health/ready')['identityVerified']
        endpoints.append(url)
        unknown = '''import socket,http.client
c=http.client.HTTPConnection('herd.local');c.sock=socket.socket(socket.AF_UNIX,socket.SOCK_STREAM);c.sock.connect('/run/herd/gateway.sock')
c.request('GET','/agent',headers={'X-Herd-Agent':'suricata'});r=c.getresponse();assert r.status==403
print('unknown-kernel-uid:PASS')'''
        assert 'PASS' in docker('exec','--user','62099:1003',name,'python3','-c',unknown)
        probe = '''import sys,os,socket,json,http.client
sys.path.insert(0,'/app')
from container_agent import isolate
isolate(sys.argv[1])
for family,kind in [(socket.AF_INET,socket.SOCK_DGRAM),(socket.AF_NETLINK,socket.SOCK_RAW)]:
 try:socket.socket(family,kind)
 except PermissionError:pass
 else:raise AssertionError('Forbidden socket allowed')
s=socket.socket(socket.AF_INET,socket.SOCK_STREAM)
try:s.connect(('192.168.0.3',12415))
except PermissionError:pass
else:raise AssertionError('Direct TCP allowed')
for path in ['/app/Herd.AgentHost.dll','/run/herd/policy.json','/state/'+('suricata' if sys.argv[1]=='hawk' else 'hawk')+'/peer-secret']:
 try:open(path,'w')
 except OSError:pass
 else:raise AssertionError('Forbidden write allowed')
assert not os.path.exists('/var/run/docker.sock')
c=http.client.HTTPConnection('herd.local');c.sock=socket.socket(socket.AF_UNIX,socket.SOCK_STREAM);c.sock.connect('/run/herd/gateway.sock')
c.request('GET','/agent',headers={'X-Herd-Agent':'forged-other-agent'})
r=c.getresponse();assert r.status==200
assert json.loads(r.read())['definition']['name']==sys.argv[1]
c.request('GET','/operator/catalog');r=c.getresponse();assert r.status==403;r.read()
print('identity-egress-filesystem:PASS')'''
        assert 'PASS' in docker('exec',name,'python3','-c',probe,role)
        process = docker('exec',name,'python3','-c',"print(open('/proc/1/status').read())")
        assert 'NoNewPrivs:\t1' in process and 'CapEff:\t0000000000000000' in process
        assert details['HostConfig']['ReadonlyRootfs'] and details['HostConfig']['Memory']==805306368
    Model.mode='slow';Model.peak=0
    with concurrent.futures.ThreadPoolExecutor(max_workers=5) as pool:
        responses=list(pool.map(lambda url:http(url+'/api/chat',{'message':'Read authorized observations.'}),endpoints[:5]))
    assert all('HERD_OK' in r['answer'] for r in responses),responses
    assert Model.peak==1,Model.peak
    if include_dolphin:
        Model.mode='dolphin'
        answer=http(endpoints[-1]+'/api/chat',{'message':'Read the authorized AI news snapshot and return the items JSON.'})
        assert json.loads(answer['answer'])['items'][0]['id']=='a'*20
        data=http(endpoints[-1]+'/api/telemetry')
        assert any(e.get('capability')=='ai.news.read' and e.get('decision')=='Executed' for e in data['events']),data
    for role,url in zip(roles,endpoints):
        data=http(url+'/api/telemetry')
        assert data['agent']==role
        assert len(data['samples'])==2
        assert all(s['principal']==role and s['inputTokens']==20 and s['outputTokens']==10 and s['totalTokens']==30 and s['durationMilliseconds']>0 for s in data['samples'])
        assert all(e['principal']==role for e in data['events'])
        if role=='falcon': assert any(e['code']=='scope-or-capability-denied' and e['decision']=='Denied' for e in data['events'])
        assert all(r['finished'] for r in data['runs'])
        assert 'HERD_OK' not in json.dumps(data) and 'Read authorized observations' not in json.dumps(data)
    if os.environ.get('HERD_VERIFY_UI')=='1':
        Model.mode='console'
        subprocess.run(['node',str(ROOT/'run/verify_console.mjs')],cwd=ROOT,env={**os.environ,'HERD_UI_URL':endpoints[1],'HERD_EXPECTED_AGENT_COUNT':str(len(roles))},check=True)

    # An idle restart must retain operational metadata without another model request.
    name = owned[0][0]
    before = docker('exec',name,'cat','/state/suricata/last-run.json')
    docker('restart',name)
    details=json.loads(docker('inspect',name))[0]
    endpoints[0]='http://127.0.0.1:'+details['NetworkSettings']['Ports']['8080/tcp'][0]['HostPort']
    for _ in range(100):
        try:
            if http(endpoints[0]+'/health/ready')['identityVerified']:break
        except OSError:pass
        time.sleep(.1)
    else:raise RuntimeError('Restarted agent did not become ready: '+docker('logs',name))
    assert docker('exec',name,'cat','/state/suricata/last-run.json')==before
    print(json.dumps(dict(containers=len(roles),dolphinSnapshotRead=include_dolphin,newAnimalDefaultDeny=True,distinctKernelIdentities=True,unprivileged=True,readOnlyRoot=True,
        noDirectTcpUdp=True,noDockerSocket=True,forgedIdentityIgnored=True,unknownUidDenied=True,stateSurvivesRestart=True,sharedInferencePeak=Model.peak,
        realGpuRequests=0,mafRoundTrips=len(roles))))
finally:
    for name,volume in owned:
        subprocess.run(['docker','rm','-f',name],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        subprocess.run(['docker','volume','rm',volume],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    f.close()
