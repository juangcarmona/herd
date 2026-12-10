#!/usr/bin/env python3
"""Run the migrated daily Suricata assessment through its bounded agent API."""
import json
import os
from pathlib import Path
import urllib.request

url = os.environ.get('HERD_SURICATA_URL', 'http://192.168.0.3:17641')
request = urllib.request.Request(url+'/api/chat', headers={'Content-Type':'application/json'},
    data=json.dumps({'message':'Read your authorized Bastion health, resource and service observations. Summarize problems with evidence and propose bounded next steps. Do not execute repairs.'}).encode())
with urllib.request.urlopen(request, timeout=140) as response:
    value=json.load(response)
if not value.get('answer'):
    raise SystemExit('Assessment did not return an answer')
folder=Path.home()/'.local/state/herd-runtime/assessments';folder.mkdir(parents=True,exist_ok=True);folder.chmod(0o700)
output=folder/'suricata-latest.json';output.write_text(json.dumps(value));output.chmod(0o600)
print('Suricata daily assessment completed; private report updated.')
