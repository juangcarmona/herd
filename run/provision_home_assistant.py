#!/usr/bin/env python3
"""Validate and stage a gateway-only HA credential from a private operator terminal."""
import argparse
import getpass
import hashlib
import ipaddress
import json
import os
from pathlib import Path
import re
import sys
import urllib.error
import urllib.parse
import urllib.request


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *_):
        return None


def stage(runtime, node, directory, token):
    runtime_bytes = runtime.read_bytes()
    connection = json.loads(runtime_bytes)['homeAssistant'][node]
    variable = connection['tokenEnvironment']
    uri = urllib.parse.urlsplit(connection['endpoint'])
    if not re.fullmatch(r'[A-Z][A-Z0-9_]{0,63}', variable) or not re.fullmatch(r'[A-Za-z0-9_.-]{16,8192}', token):
        raise ValueError('Invalid credential reference or token format.')
    if uri.scheme not in ('http', 'https') or uri.username or uri.password or uri.query or uri.fragment or uri.path not in ('', '/'):
        raise ValueError('Invalid configured Home Assistant root.')
    if uri.scheme == 'http':
        address = ipaddress.ip_address(uri.hostname)
        if not any(address in ipaddress.ip_network(network) for network in ('127.0.0.0/8', '10.0.0.0/8', '172.16.0.0/12', '192.168.0.0/16', '::1/128')):
            raise ValueError('Plain HTTP requires an explicitly trusted private address.')
    entity = connection['entityIds'][0]
    if not re.fullmatch(r'sensor\.[a-z0-9_]{1,120}', entity):
        raise ValueError('A permitted sensor is required for credential validation.')
    directory = directory.resolve()
    if any((parent / '.git').exists() for parent in (directory, *directory.parents)):
        raise ValueError('Credentials must remain outside Git.')
    if directory.exists():
        raise ValueError('Use a new private provisioning directory.')
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())
    request = urllib.request.Request(connection['endpoint'].rstrip('/') + '/api/states/' + entity,
                                     headers={'Authorization': 'Bearer ' + token})
    try:
        with opener.open(request, timeout=10) as response:
            raw = response.read(2*1024*1024+1)
            if len(raw) > 2*1024*1024:
                raise ValueError('Source response exceeded the validation limit.')
            state = json.loads(raw)
            if not isinstance(state, dict) or state.get('entity_id') != entity or not isinstance(state.get('state'), str):
                raise ValueError('Source response did not match the permitted sensor.')
    except urllib.error.HTTPError as error:
        error.close()
        raise ValueError('Home Assistant credential validation failed; no credential was staged.') from None
    except (urllib.error.URLError, json.JSONDecodeError, OSError):
        raise ValueError('Home Assistant credential validation failed; no credential was staged.') from None
    directory.mkdir(parents=True, mode=0o700)
    # This helper never installs a drop-in, changes policy or restarts a service.
    try:
        with open(directory / 'gateway.env', 'x', opener=lambda name, flags: os.open(name, flags, 0o600)) as file:
            file.write(variable + '=' + token + '\n')
        with open(directory / 'receipt.json', 'x', opener=lambda name, flags: os.open(name, flags, 0o600)) as file:
            json.dump(dict(activated=False, stateReadVerified=True, registryReadVerified=False,
                           credentialEnvironment=variable, node=node,
                           runtimeSha256=hashlib.sha256(runtime_bytes).hexdigest()), file, indent=2)
    except BaseException:
        # A failed attempt must not leave a partial credential behind.
        for name in ('gateway.env', 'receipt.json'):
            (directory / name).unlink(missing_ok=True)
        directory.rmdir()
        raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--runtime', type=Path, required=True)
    parser.add_argument('--node', required=True)
    parser.add_argument('--directory', type=Path, required=True)
    args = parser.parse_args()
    if not sys.stdin.isatty():
        parser.error('Run in a private interactive terminal; do not pipe a token or pass it as an argument.')
    try:
        stage(args.runtime, args.node, args.directory, getpass.getpass('Home Assistant token (hidden): '))
    except (OSError, ValueError, KeyError, IndexError):
        print('Provisioning failed; check the private runtime, scope, credential and new output directory.', file=sys.stderr)
        return 1
    print('Credential validated and staged privately. Runtime, grants and services remain unchanged.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
