#!/usr/bin/env python3
"""Share an approved synthetic Dolphin revision through a disposable local Yaker."""
import argparse
import datetime as dt
from http.client import HTTPConnection
import json
import os
from pathlib import Path
from urllib.parse import urlsplit
from uuid import uuid4

from dolphin_skill_pilot import MARKER, digest, locked_state, selected_snapshot, skill


class Memory:
    def __init__(self, base, credentials):
        url = urlsplit(base)
        if url.scheme != 'http' or url.hostname != '127.0.0.1' or url.port is None or url.netloc != f'127.0.0.1:{url.port}' or url.path or url.query or url.fragment:
            raise ValueError('This fixture requires a disposable Yaker on a loopback port.')
        info = credentials.stat()
        if credentials.is_symlink() or info.st_uid != os.getuid() or info.st_mode & 0o077:
            raise ValueError('Fixture bearer token file is not private.')
        self.token = credentials.read_text().strip()
        self.port = url.port

    def request(self, method, path, status, value=None):
        connection = HTTPConnection('127.0.0.1', self.port, timeout=8)
        try:
            connection.request(method, '/v1/memory' + path,
                               None if value is None else json.dumps(value),
                               {'Authorization': f'Bearer {self.token}', 'Content-Type': 'application/json'})
            response = connection.getresponse()
            raw = response.read(150_000)
            if response.status != status:
                raise ValueError(f'Unexpected Yaker memory status {response.status} for {method}.')
            return json.loads(raw) if raw else None
        finally:
            connection.close()


def exchange(path, sender, recipient):
    with locked_state(path) as state:
        if state['phase'] != 'qualified' or state['active'] != state['candidate']:
            raise ValueError('An approved synthetic candidate must be active in the rehearsal.')
        candidate = skill(selected_snapshot(path, state))
        guidance = candidate['content'].partition(MARKER)[2].strip()
        lesson = json.dumps({'kind': 'synthetic-skill-qualification', 'source': state['source'],
                             'revision': candidate['sha256'], 'guidance': guidance}, ensure_ascii=False)

    expires = (dt.datetime.now(dt.timezone.utc) + dt.timedelta(minutes=15)).isoformat()
    created = sender.request('POST', '/spaces', 201, {'purpose': 'agent', 'expiresAt': expires})
    space = f"/spaces/{created['id']}"
    entry_id = str(uuid4())
    private_id = str(uuid4())
    handoff = f'{space}/handoffs/{uuid4()}'
    entry = f'{space}/entries/{entry_id}'
    private = f'{space}/entries/{private_id}'
    sender.request('PUT', entry, 200, {'text': lesson, 'expectedRevision': None})
    try:
        sender.request('PUT', private, 200, {'text': 'Synthetic Dolphin private note.', 'expectedRevision': None})
        if sender.request('GET', entry, 200)['text'] != lesson:
            raise ValueError('Yaker returned a different private revision.')
        sender.request('PUT', handoff, 201, {'recipient': 'editorial-specialist',
                       'entries': [{'entryId': entry_id, 'revision': 1}]})
        recipient.request('GET', private, 404)
        manifest = recipient.request('GET', handoff, 200)
        if manifest['entries'] != [{'id': entry_id, 'revision': 1, 'text': lesson}]:
            raise ValueError('Yaker returned a different synthetic handoff manifest.')
        receipt = recipient.request('PUT', f'{handoff}/receipt', 200)
        if receipt != recipient.request('PUT', f'{handoff}/receipt', 200):
            raise ValueError('Yaker returned a different receipt on replay.')
        sender.request('DELETE', handoff, 204)
        recipient.request('GET', handoff, 404)
        recipient.request('PUT', f'{handoff}/receipt', 404)
        return {'bodySha256': digest(lesson), 'skillSha256': candidate['sha256'],
                'entries': len(manifest['entries']), 'receiptReplay': True,
                'privateNoteDenied': True, 'revocationChecked': True}
    finally:
        sender.request('DELETE', entry, 204)
        sender.request('DELETE', private, 204)
        sender.request('PUT', f'{space}/close', 204)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--directory', required=True, type=Path)
    parser.add_argument('--url', required=True)
    parser.add_argument('--dolphin-token', required=True, type=Path)
    parser.add_argument('--specialist-token', required=True, type=Path)
    args = parser.parse_args()
    try:
        print(json.dumps(exchange(args.directory, Memory(args.url, args.dolphin_token),
                                  Memory(args.url, args.specialist_token)), indent=2))
    except (OSError, ValueError) as error:
        parser.exit(1, f'{error}\n')


if __name__ == '__main__':
    main()
