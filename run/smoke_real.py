#!/usr/bin/env python3
"""Explicit real-model smoke: one isolated MAF run, at most two requests, 512 output tokens each."""
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'tests'))
from test_process_integration import Fixture

fixture = Fixture(real=True)
try:
    result = fixture.host(extra=['--prompt', 'Responde solo HERD_OK. No llames herramientas.'], isolated=True)
    if result.returncode:
        print(result.stderr, file=sys.stderr)
        raise SystemExit(result.returncode)
    if 'HERD_OK' not in result.stdout:
        raise SystemExit('Model did not return the required confirmation within the bounded run.')
    runs = json.loads((fixture.dir/'control/runs.json').read_text())
    run = next(iter(runs.values()))
    audit = [json.loads(v) for v in (fixture.dir/'control/audit.jsonl').read_text().splitlines()]
    print(json.dumps({'agent': 'suricata', 'model': 'qwen4-ninfer', 'endpoint': 'http://127.0.0.1:12415/v1',
        'isolatedProcess': True, 'iterations': run['iterations'], 'actualTokens': run['actualTokens'],
        'completedModelRequests': sum(v['capability'] == 'inference' and v['decision'] == 'Executed' for v in audit),
        'nonEmptyResponse': bool(result.stdout.strip()), 'confirmationReceived': 'HERD_OK' in result.stdout,
        'maxOutputTokensPerRequest': 512}, indent=2))
finally:
    fixture.close()
