#!/usr/bin/env python3
"""Verify the module identity in the actual workspace with owned fixture data."""
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tests'))
from test_pack_conversations import PackProcessJourney


case = PackProcessJourney()
try:
    case.setUp()
    subprocess.run(['node', str(ROOT / 'run/verify_brand_browser.mjs')], cwd=ROOT,
                   env={**os.environ, 'HERD_BRAND_FIXTURE': '1'}, check=True, timeout=90)
    assert not case.model.calls, 'Brand navigation triggered inference'
finally:
    case.doCleanups()
