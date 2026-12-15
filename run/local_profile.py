#!/usr/bin/env python3
"""Create a private, single-identity development profile; never installs or starts services."""
import argparse
import json
import os
from pathlib import Path

root = Path(__file__).resolve().parents[1]
p = argparse.ArgumentParser(description=__doc__)
p.add_argument('--agent', choices=['suricata', 'hawk', 'spider', 'shepherd'], default='suricata')
p.add_argument('--directory', type=Path, required=True)
p.add_argument('--observation-file', type=Path)
a = p.parse_args()
directory = a.directory.resolve()
directory.mkdir(mode=0o700, parents=True, exist_ok=True)
if any(directory.iterdir()):
    p.error('Choose an empty dedicated directory; existing configuration is preserved')
os.chmod(directory, 0o700)
config = json.loads((root/'config/runtime.example.json').read_text())
config.update(socketPath=str(directory/'gateway.sock'), stateDirectory=str(directory/'control'),
              agentsDirectory=str(root/'agents'), collectorDirectory=str(root/'src/collector'))
definition = json.loads((root/'agents'/a.agent/'agent.json').read_text())
bindings = definition.get('skills') or {}
if bindings.get('required') or bindings.get('optional'):
    catalog = root/'.state/runtime-skills.json'
    if not catalog.is_file():
        p.error('Run python3 run/build_skill_catalog.py before creating a profile with skill bindings')
    config['skillCatalogFile'] = str(catalog)
config['principals'] = [v for v in config['principals'] if v['name'] == a.agent]
config['principals'][0]['uid'] = os.getuid()
if a.observation_file:
    config['observationFile'] = str(a.observation_file.resolve())
(directory/'agent').mkdir(mode=0o700)
file = directory/'runtime.json'
file.write_text(json.dumps(config, indent=2)+'\n')
os.chmod(file, 0o600)
print(file)
print('Development only: one UID maps to one identity. Use the isolation launcher for AgentHost.')
