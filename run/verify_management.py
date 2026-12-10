#!/usr/bin/env python3
"""Browser checks against an owned operator fixture; never restart the live service."""
import os
from pathlib import Path
import subprocess
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tests'))
from test_process_integration import Fixture, ROOT
f=Fixture(operator=True)
try:
    subprocess.run(['node',str(ROOT/'run/verify_management.mjs')],cwd=ROOT,env={**os.environ,'HERD_OPERATOR_TEST':'1'},check=True,timeout=120)
finally: f.close()
