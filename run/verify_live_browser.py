#!/usr/bin/env python3
"""Owned native-MAF/public-stream browser journey; no real inference or sources."""
import os
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tests'))
import test_pack_conversations as existing
from test_pack_streaming import StreamingModel

fixture=existing.PackProcessJourney(methodName='runTest')
try:
    fixture.setUp()
    fixture.model.RequestHandlerClass=StreamingModel
    fixture.model.interrupt=False
    fixture.model.tool_cycle=True
    fixture.start_worker()
    subprocess.run(['node',str(ROOT/'run/verify_live_browser.mjs')],cwd=ROOT,
        env={**os.environ,'HERD_LIVE_FIXTURE':'1','HERD_LIVE_MODEL':f'http://127.0.0.1:{fixture.model.server_port}'},
        check=True,timeout=100)
    assert len(fixture.model.calls)==3, 'Expected two complete model cycles and one interrupted cycle'
    assert all(call['stream'] for call in fixture.model.calls)
finally:
    fixture.doCleanups()
