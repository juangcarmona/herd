#!/usr/bin/env python3
"""Qualify published applications through isolated MAF + fake inference, without GPU use."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root/'tests'))
from test_process_integration import Fixture, uds, DOTNET

package = root/'.state/package'
for app in ['agent/Herd.AgentHost.dll', 'control/Herd.ControlPlane.dll', 'edge/Herd.EdgeRuntime.dll']:
    if not (package/app).is_file():
        raise SystemExit('Publish all three applications first; see the runbook.')
shutil.copytree(root/'agents', package/'agents', dirs_exist_ok=True)
(package/'collector').mkdir(exist_ok=True)
for source in (root/'src/collector').glob('*.py'):
    if not source.name.startswith('test_'):
        shutil.copyfile(source, package/'collector'/source.name)
(package/'run').mkdir(exist_ok=True)
shutil.copyfile(root/'run/isolate_agent.py', package/'run/isolate_agent.py')
fixture = Fixture()
try:
    fixture.process.terminate(); fixture.process.wait(8)
    if fixture.socket.exists():
        fixture.socket.unlink()
    cfg = Path(fixture.env['HERD_RUNTIME_CONFIG'])
    settings = json.loads(cfg.read_text())
    settings.update(agentsDirectory=str(package/'agents'), collectorDirectory=str(package/'collector'))
    cfg.write_text(json.dumps(settings))
    fixture.process = subprocess.Popen([DOTNET, str(package/'control/Herd.ControlPlane.dll')], cwd=package/'control', env=fixture.env, stdout=fixture.log, stderr=subprocess.STDOUT)
    for _ in range(150):
        if fixture.process.poll() is not None:
            fixture.log.seek(0); raise RuntimeError(fixture.log.read())
        try:
            if uds(fixture.socket, '/health/live')[0] == 200:
                break
        except OSError:
            pass
        time.sleep(.1)
    else:
        raise RuntimeError('Published gateway did not become available.')
    state = fixture.dir/'published-agent'; state.mkdir()
    command = ['/usr/bin/python3', str(package/'run/isolate_agent.py'), '--state', str(state), '--read', str(package/'agent'), '--', DOTNET, str(package/'agent/Herd.AgentHost.dll'), '--agent', 'suricata', '--prompt', 'Read health evidence.']
    result = subprocess.run(command, cwd=state, env={**fixture.env, 'HERD_AGENT_STATE': str(state)}, capture_output=True, text=True, timeout=30)
    if result.returncode or 'HERD_OK' not in result.stdout:
        raise RuntimeError('Published isolated AgentHost failed: '+result.stderr)
    audit = [json.loads(v) for v in (fixture.dir/'control/audit.jsonl').read_text().splitlines()]
    if not any(v['capability'] == 'system.health.read' and v['decision'] == 'Executed' for v in audit):
        raise RuntimeError('Published collector vertical slice was not executed.')
    print(json.dumps({'publishedControlPlane': True, 'publishedAgentHost': True, 'publishedCollectors': True,
                      'isolatedMafToolRoundTrip': True, 'fakeInference': True, 'gpuRequests': 0}))
finally:
    fixture.close()
