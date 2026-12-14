#!/usr/bin/env python3
"""Explicit real-model comparison against owned HA fixtures; never contacts a household."""
import argparse
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tests'))
from test_home_assistant import HomeAssistantReads
from test_process_integration import DOTNET, uds


def write(path, value):
    with open(path, 'x', opener=lambda name, flags: os.open(name, flags, 0o600)) as file:
        json.dump(value, file, ensure_ascii=False, indent=2)


def run_case(directory, case, variant, baseline, profile):
    owned = HomeAssistantReads()
    try:
        owned.setUp()
        fixture = owned.f
        uds(fixture.socket, f"/runs/{owned.ticket['executionId']}/close", {})
        agentpath = Path(owned.config['agentsDirectory']) / 'shepherd/agent.json'
        agent = json.loads(agentpath.read_text())
        agent['skills'] = {'required': ['home-assistant'] if variant == 'with_skill' else [], 'optional': []}
        agent['budgets'].update(maxIterations=4, maxRunSeconds=120, maxOutputTokens=None, maxReservedTokensPerRun=None)
        agentpath.write_text(json.dumps(agent))
        if variant == 'without_skill':
            (agentpath.parent / 'instructions.md').write_text(baseline)
        if case == 'ambiguous-temperature':
            owned.source.registries['config/entity_registry/list'][1].pop('area_id')
        owned.config['inferenceProfiles']['local'] = profile
        owned.start_gateway()
        metadata = json.loads(uds(fixture.socket, '/agent')[1])
        assert [x['name'] for x in metadata['skills']] == (['home-assistant'] if variant == 'with_skill' else [])
        # Only the owned gateway receives this fixture credential.
        fixture.env.pop('HERD_TEST_HA_TOKEN', None)
        state = fixture.dir / 'evaluated-agent'
        state.mkdir(mode=0o700)
        prompt = (ROOT / 'skills/home-assistant/evals' / case / 'prompt.md').read_text().split('---', 2)[2].strip()
        command = [sys.executable, str(ROOT / 'run/isolate_agent.py'), '--state', str(state),
                   '--read', str(ROOT / 'src/Herd.AgentHost/bin/Debug/net10.0'), '--',
                   DOTNET, str(ROOT / 'src/Herd.AgentHost/bin/Debug/net10.0/Herd.AgentHost.dll'),
                   '--agent', 'shepherd', '--prompt', prompt]
        started = time.monotonic()
        result = subprocess.run(command, env={**fixture.env, 'HERD_AGENT_STATE': str(state)},
                                capture_output=True, text=True, timeout=140)
        telemetry = json.loads(uds(fixture.socket, '/telemetry')[1])
        audit = [json.loads(line) for line in (fixture.dir / 'control/audit.jsonl').read_text().splitlines()]
        target = directory / case / variant
        target.mkdir(parents=True, mode=0o700)
        write(target / 'result.json', dict(exitCode=result.returncode, answer=result.stdout,
              error=result.stderr, durationSeconds=time.monotonic()-started,
              source='owned synthetic HA; actual configured local model',
              selectedSkills=[dict(name=x['name'], sha256=x['sha256']) for x in metadata['skills']],
              sourceRequests=owned.source.calls, sourceCommands=owned.source.commands,
              telemetry=telemetry, audit=audit))
        assertions = [p.read_text().split('---', 2)[2].strip() for p in
                      sorted((ROOT / 'skills/home-assistant/evals' / case / 'graders').glob('*.md'))]
        if not (target.parent / 'eval_metadata.json').exists():
            write(target.parent / 'eval_metadata.json', dict(eval_name=case, prompt=prompt, assertions=assertions))
        samples = telemetry.get('samples', [])
        write(target / 'timing.json', dict(total_tokens=sum(x.get('totalTokens', 0) or 0 for x in samples),
              duration_ms=round((time.monotonic()-started)*1000), total_duration_seconds=time.monotonic()-started))
        (target / 'outputs').mkdir(mode=0o700)
        with open(target / 'outputs/answer.md', 'x', opener=lambda name, flags: os.open(name, flags, 0o600)) as file:
            file.write(result.stdout)
        print(json.dumps(dict(case=case, variant=variant, exitCode=result.returncode,
              modelRequests=len(telemetry.get('samples', [])), savedTo=str(target)), ensure_ascii=False), flush=True)
        return result.returncode == 0
    finally:
        owned.doCleanups()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--runtime', type=Path, required=True, help='Private runtime supplies only its local inference profile.')
    parser.add_argument('--directory', type=Path, required=True, help='New private output directory outside Git.')
    parser.add_argument('--baseline-revision', required=True, help='Pre-change Git revision for the original Shepherd mission.')
    args = parser.parse_args()
    directory = args.directory.resolve()
    if any((parent / '.git').exists() for parent in (directory, *directory.parents)):
        parser.error('Evaluation output must be outside Git.')
    profile = json.loads(args.runtime.read_text())['inferenceProfiles']['local']
    if profile['endpoint'] != 'http://127.0.0.1:12415/v1' or profile.get('apiKeyEnvironment'):
        parser.error('This bounded evaluation supports only the existing credential-free local provider.')
    baseline_revision = subprocess.run(['git', 'rev-parse', '--verify', args.baseline_revision + '^{commit}'], cwd=ROOT,
                                       capture_output=True, text=True, check=True).stdout.strip()
    baseline = subprocess.run(['git', 'show', baseline_revision + ':agents/shepherd/instructions.md'], cwd=ROOT,
                              capture_output=True, text=True, check=True).stdout
    directory.mkdir(parents=True, mode=0o700)
    content = (ROOT / 'skills/home-assistant/SKILL.md').read_text()
    write(directory / 'skill.json', dict(content=content, sha256=hashlib.sha256(content.encode()).hexdigest()))
    write(directory / 'plan.json', dict(createdAtUtc=dt.datetime.now(dt.timezone.utc).isoformat(),
          maxRuns=6, maxModelRequestsPerRun=4, maxSecondsPerRun=120,
          realHouseholdAccess=False, realDeviceActions=False,
          baselineRevision=baseline_revision, baseline='pre-change Shepherd mission without skill', model=profile['model']))
    for case in ('room-temperature', 'ambiguous-temperature', 'unavailable-device-action'):
        for variant in ('with_skill', 'without_skill'):
            if not run_case(directory, case, variant, baseline, profile):
                return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
