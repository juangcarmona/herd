#!/usr/bin/env python3
"""Capture the real workspace with owned fixture data; never use live services."""
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tests'))
from test_pack_conversations import PackProcessJourney
from test_process_integration import uds


def main():
    case = PackProcessJourney()
    try:
        case.setUp()
        case.f.process.terminate()
        case.f.process.wait(8)
        # These identities exist only inside this private, short-lived test gateway.
        names = {p['name'] for p in case.config['principals']}
        for index, name in enumerate(['suricata', 'hawk', 'spider', 'shepherd', 'cricket', 'dolphin', 'owl']):
            if name not in names:
                case.config['principals'].append(dict(uid=62001 + index, name=name,
                    kind='agent', nodes=['bastion'], grants=[]))
        case.path.write_text(json.dumps(case.config))
        case.start_gateway()
        status, thread = case.http('/operator/pack/threads',
            dict(title='Meet your pack', requestKey='icon-preview-thread'))
        assert status == 200, thread
        status, _ = case.http(f"/operator/pack/threads/{thread['id']}/messages",
            dict(message='Which specialist can help with each part of my day?', requestKey='icon-preview-question'))
        assert status == 200
        status, raw = uds(case.f.socket, '/pack/claim', {})
        assert status == 200, raw
        turn = json.loads(raw)['turn']
        answer = ('## A specialist for each kind of question\n\n'
            '- **Suricata** reviews host health and resources.\n'
            '- **Hawk** helps with network inventory, while **Spider** reviews routes and connectivity.\n'
            '- **Shepherd** works with independently authorized household sources.\n'
            '- **Cricket** finds conference opportunities, and **Dolphin** prepares source-linked newsletters.\n\n'
            'Choose a specialist below, or keep talking to **Owl** to coordinate the next step.\n\n'
            'Local preview with test data. No live household or infrastructure reads have been made.')
        status, raw = uds(case.f.socket, '/pack/complete', dict(turnId=turn['id'], claimId=turn['claimId'], answer=answer))
        assert status == 200, raw
        subprocess.run(['node', str(ROOT / 'run/verify_agent_icons_browser.mjs')], cwd=ROOT,
            env={**os.environ, 'HERD_ICON_TEST_THREAD':thread['id']}, check=True, timeout=120)
        assert not case.model.calls, 'Illustration display triggered inference'
    finally:
        case.doCleanups()


if __name__ == '__main__':
    main()
