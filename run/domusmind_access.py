#!/usr/bin/env python3
"""Private operator preparation and PKCE enrollment; never activates workers or requests household writes."""
import argparse
import base64
import datetime as dt
import fcntl
import hashlib
import json
import os
from pathlib import Path
import secrets
import stat
import urllib.error
import urllib.parse
import urllib.request

SCOPE = 'mcp.agenda.read offline_access'
CAPABILITIES = ('domusmind.children.resolve', 'domusmind.agenda.read')
GATES = ('domusmindProductAccepted', 'householdTimeZoneEstablished', 'httpsVerified', 'networkScopeVerified',
         'persistentSigningCertificateVerified', 'persistentEncryptionCertificateVerified', 'herdClientAndRedirectVerified',
         'adultConsentChannelReady', 'householdWritesDisabled')


def now():
    return dt.datetime.now(dt.timezone.utc)


def private_parent(path):
    parents = [path.parent, *path.parent.parents]
    if stat.S_IMODE(path.parent.stat().st_mode) & 0o077 or any(p.is_symlink() or p.name == '.git' or (p/'.git').exists() for p in parents):
        raise ValueError('Private storage outside Git and symlink trees is required.')


def private_read(path):
    path = Path(path).absolute()
    if path.is_symlink() or not path.is_file() or path.stat().st_size > 48000 or stat.S_IMODE(path.stat().st_mode) != 0o600:
        raise ValueError('A regular mode-0600 private file is required.')
    private_parent(path)
    return json.loads(path.read_text())


def private_write(path, data):
    path = Path(path)
    private_parent(path)
    if path.is_symlink():
        raise ValueError('Private destination required.')
    temporary = path.with_name(path.name + '.' + secrets.token_hex(8))
    try:
        fd = os.open(temporary, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        with os.fdopen(fd, 'w') as stream:
            stream.write(json.dumps(data, indent=2) + '\n')
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


def https(value):
    p = urllib.parse.urlsplit(value)
    if p.scheme != 'https' or not p.hostname or p.username or p.password or p.query or p.fragment:
        raise ValueError('A fixed HTTPS URI without credentials, query or fragment is required.')
    return p


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *_):
        raise ValueError('Redirect rejected.')


def request_json(url, fields=None, headers=None):
    https(url)
    request = urllib.request.Request(url, data=urllib.parse.urlencode(fields).encode() if fields is not None else None,
                                     headers={'Accept': 'application/json', **(headers or {})})
    # Normal platform CA validation; neither a proxy nor a TLS bypass is accepted.
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())
    with opener.open(request, timeout=10) as response:
        raw = response.read(65537)
        if len(raw) > 65536:
            raise ValueError('Response limit exceeded.')
        return json.loads(raw)


def prepare(directory):
    directory.mkdir(mode=0o700, parents=True, exist_ok=True)
    if directory.is_symlink() or stat.S_IMODE(directory.stat().st_mode) & 0o077:
        raise ValueError('Preparation directory must be mode 0700.')
    if any((directory/name).exists() for name in ('activation-plan.json', 'connection.json')):
        raise ValueError('Preparation already exists; preserve the operator configuration.')
    private_write(directory/'activation-plan.json', dict(activated=False, gates={g: False for g in GATES},
                  redirectUri='https://herd.home.invalid/domusmind/callback', productDecisionReference=None,
                  timeZoneDecisionReference=None))
    private_write(directory/'connection.json', dict(node='node-home', issuer='https://domusmind.home.invalid/',
                  resource='https://domusmind.home.invalid/mcp', clientId='domusmind-herd-agent', credentialFile=str(directory/'tokens.json'),
                  householdId=None, memberIds=[], householdTimeZone=None, timeZoneAuthority=None))
    print('Private inactive templates prepared. No credentials, policy, containers or services were changed.')


def connection(directory, runtime_path):
    plan = private_read(directory/'activation-plan.json')
    c = private_read(directory/'connection.json')
    if plan.get('activated') is not False or any(plan.get('gates', {}).get(g) is not True for g in GATES):
        raise ValueError('Activation prerequisites are incomplete; consult the private plan.')
    if not plan.get('productDecisionReference') or not plan.get('timeZoneDecisionReference') or not c.get('timeZoneAuthority'):
        raise ValueError('Product and household timezone decision references are required.')
    https(c['issuer'])
    if c['resource'] != urllib.parse.urljoin(c['issuer'], 'mcp') or urllib.parse.urlsplit(c['issuer']).path != '/':
        raise ValueError('Issuer/resource binding mismatch.')
    redirect = https(plan['redirectUri'])
    if redirect.hostname.endswith('.invalid') or urllib.parse.urlsplit(c['issuer']).hostname.endswith('.invalid'):
        raise ValueError('Replace the inactive reserved URI placeholders.')
    from zoneinfo import ZoneInfo
    ZoneInfo(c['householdTimeZone'])
    runtime = json.loads(runtime_path.read_text())
    p = next((p for p in runtime['principals'] if p.get('name') == 'shepherd' and p.get('kind') == 'agent'), None)
    if p is None or any(not any(g.get('capability') == cap and g.get('node') == c['node'] and
                               g.get('resource') == 'children-agenda' and not g.get('approvalRequired', False)
                               for g in p.get('grants', [])) for cap in CAPABILITIES):
        raise ValueError('Exact independent Shepherd policy grants are required in the candidate configuration.')
    if runtime.get('domusMindAgenda', {}).get('shepherd') != c:
        raise ValueError('Candidate runtime must contain the reviewed connection exactly.')
    if Path(c['credentialFile']) != directory.absolute()/'tokens.json':
        raise ValueError('Enrollment must use its dedicated private token file.')
    if not c.get('householdId') or not c.get('memberIds') or len(set(c['memberIds'])) != len(c['memberIds']):
        raise ValueError('Explicit household and selected-child IDs are required.')
    import uuid
    if any(uuid.UUID(x).int == 0 for x in [c['householdId'], *c['memberIds']]):
        raise ValueError('Nonempty household and member UUIDs are required.')
    return plan, c, p


def preflight(c):
    metadata = request_json(urllib.parse.urljoin(c['issuer'], '.well-known/oauth-authorization-server'))
    resource = request_json(urllib.parse.urljoin(c['issuer'], '.well-known/oauth-protected-resource/mcp'))
    if metadata.get('issuer') != c['issuer'] or resource.get('resource') != c['resource']:
        raise ValueError('Issuer or protected-resource metadata mismatch.')
    if resource.get('authorization_servers') != [metadata['issuer']]:
        raise ValueError('Unexpected authorization server.')
    if metadata.get('authorization_endpoint') != urllib.parse.urljoin(c['issuer'], 'oauth/authorize') or metadata.get('token_endpoint') != urllib.parse.urljoin(c['issuer'], 'oauth/token'):
        raise ValueError('Fixed OAuth endpoints do not match discovery.')
    if 'S256' not in metadata.get('code_challenge_methods_supported', []) or 'mcp.agenda.read' not in metadata.get('scopes_supported', []):
        raise ValueError('Required PKCE or read-only scope is unavailable.')


def begin(directory, runtime_path):
    plan, c, p = connection(directory, runtime_path)
    preflight(c)
    verifier = secrets.token_urlsafe(48)
    state = secrets.token_urlsafe(32)
    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b'=').decode()
    fields = dict(client_id=c['clientId'], response_type='code', redirect_uri=plan['redirectUri'], scope=SCOPE,
                  resource=c['resource'], household_id=c['householdId'], state=state, code_challenge=challenge, code_challenge_method='S256')
    private_write(directory/'pending.json', dict(state=state, verifier=verifier, principal=p['name'], uid=p['uid'],
                  expiresAt=(now()+dt.timedelta(minutes=5)).isoformat(), connection=c, redirectUri=plan['redirectUri']))
    private_write(directory/'authorization-request.json', dict(url=urllib.parse.urljoin(c['issuer'], 'oauth/authorize')+'?'+urllib.parse.urlencode(fields),
                  integrationName=p['name'], instruction='Authenticate directly with DomusMind as an adult; select only the reviewed children. Store callback and grant receipt privately.'))
    print('Private PKCE authorization request prepared; adult consent is still required. No token was issued or worker activated.')


def finish(directory, runtime_path, callback_file, grant_file):
    plan, c, p = connection(directory, runtime_path)
    with open(directory/'enrollment.lock', 'a', opener=lambda path, flags: os.open(path, flags, 0o600)) as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        pending = private_read(directory/'pending.json')
        callback = private_read(callback_file)['callbackUrl']
        grant = private_read(grant_file)
        uri = urllib.parse.urlsplit(callback)
        target = urllib.parse.urlsplit(plan['redirectUri'])
        values = urllib.parse.parse_qs(uri.query, strict_parsing=True)
        if any(len(v) != 1 for v in values.values()) or set(values)-{'state', 'code', 'iss'}:
            raise ValueError('Invalid authorization callback.')
        if (uri.scheme, uri.netloc, uri.path, uri.fragment) != (target.scheme, target.netloc, target.path, '') or values.get('state') != [pending['state']]:
            raise ValueError('Authorization callback/state mismatch.')
        if values.get('iss', [c['issuer']])[0] != c['issuer']:
            raise ValueError('Authorization response issuer mismatch.')
        if pending['connection'] != c or pending['principal'] != p['name'] or pending['uid'] != p['uid'] or dt.datetime.fromisoformat(pending['expiresAt']) <= now():
            raise ValueError('Expired or changed enrollment binding.')
        expiry = dt.datetime.fromisoformat(grant['expiresAtUtc'].replace('Z', '+00:00'))
        if grant.get('integrationName') != p['name'] or grant.get('householdId') != c['householdId'] or sorted(grant.get('memberIds', [])) != sorted(c['memberIds']) or grant.get('scopes') != ['mcp.agenda.read'] or expiry <= now() or not grant.get('authorizationId'):
            raise ValueError('Adult-exported grant receipt does not match the reviewed integration.')
        (directory/'pending.json').unlink()  # A failed exchange requires a new state/verifier; never replay a consumed callback.
        token = request_json(urllib.parse.urljoin(c['issuer'], 'oauth/token'), dict(grant_type='authorization_code',
                             client_id=c['clientId'], code=values['code'][0], code_verifier=pending['verifier'],
                             redirect_uri=plan['redirectUri'], resource=c['resource']))
        scopes = token.get('scope', '').split()
        if token.get('token_type') != 'Bearer' or 'mcp.agenda.read' not in scopes or set(scopes)-{'mcp.agenda.read','offline_access'} or not 1 <= token.get('expires_in', 0) <= 900:
            raise ValueError('Invalid issued token contract.')
        if any(not isinstance(token.get(key), str) or not 0 < len(token[key]) <= 16000 or any(ord(x)<32 for x in token[key]) for key in ('access_token','refresh_token')):
            raise ValueError('Missing or invalid issued credentials.')
        private_write(Path(c['credentialFile']), dict(principal=p['name'], issuer=c['issuer'], resource=c['resource'], clientId=c['clientId'],
                      householdId=c['householdId'], memberIds=c['memberIds'], integrationName=grant['integrationName'],
                      authorizationId=grant['authorizationId'], scope=' '.join(scopes), grantExpiresAt=expiry.isoformat(),
                      accessExpiresAt=(now()+dt.timedelta(seconds=token['expires_in'])).isoformat(),
                      accessToken=token['access_token'], refreshToken=token['refresh_token']))
        print('Private delegated credentials stored. Runtime activation and real read/revocation qualification remain separate.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('prepare','preflight','begin','finish'))
    parser.add_argument('--directory', type=Path, required=True)
    parser.add_argument('--runtime-config', type=Path)
    parser.add_argument('--callback-file', type=Path)
    parser.add_argument('--grant-file', type=Path)
    args = parser.parse_args()
    try:
        if args.action == 'prepare':
            prepare(args.directory.absolute())
        else:
            if args.runtime_config is None:
                raise ValueError('Candidate runtime configuration is required.')
            if args.action == 'preflight':
                _, c, _ = connection(args.directory, args.runtime_config)
                preflight(c)
                print('HTTPS discovery and reviewed prerequisites passed; no runtime activated.')
            elif args.action == 'begin':
                begin(args.directory, args.runtime_config)
            else:
                if args.callback_file is None or args.grant_file is None:
                    raise ValueError('Private callback and adult grant receipt files are required.')
                finish(args.directory, args.runtime_config, args.callback_file, args.grant_file)
    except (ValueError, KeyError, TypeError, OSError, urllib.error.URLError):
        # Never echo URLs, callback codes, provider errors or credential-bearing exception strings.
        print('DomusMind enrollment blocked: prerequisites, private-file contract, authorization or verified HTTPS failed.')
        return 1
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
