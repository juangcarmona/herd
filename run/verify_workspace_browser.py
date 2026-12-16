#!/usr/bin/env python3
"""Exercise the shared UI against owned gateways, without house or GPU requests."""
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'tests'))
from test_pack_conversations import PackProcessJourney
from test_process_integration import Fixture, Model, uds


def browser(mode, **values):
    subprocess.run(['node', str(ROOT/'run/verify_workspace_browser.mjs')], cwd=ROOT,
        env={**os.environ, 'HERD_WORKSPACE_TEST':mode, **values}, check=True, timeout=120)


def main():
    case = PackProcessJourney()
    try:
        case.setUp()
        thread = case.thread()
        status, body = uds(case.f.socket, '/runs', {'eventId':'owned-workspace-history'})
        assert status == 200, body
        execution = json.loads(body)['executionId']
        assert uds(case.f.socket, '/tasks/'+execution,
            {'question':'Owned independent query', 'requestKey':'owned-workspace-history'})[0] == 200
        assert uds(case.f.socket, '/tasks/'+execution+'/result',
            {'status':'returned','answer':'OWNED_RETAINED_RESULT <img src=x onerror=window.__injected=true>'})[0] == 200
        uds(case.f.socket, '/runs/'+execution+'/close', {})
        browser('enabled', HERD_TEST_THREAD=thread, HERD_TEST_TASK=execution)
        assert not case.model.calls, 'Navigation or history triggered inference'
    finally:
        case.doCleanups()
    fixture = Fixture(operator=True)
    try:
        calls = Model.calls
        browser('disabled')
        assert Model.calls == calls, 'Disabled pack navigation triggered inference'
    finally:
        fixture.close()


if __name__ == '__main__':
    main()
