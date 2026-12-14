#!/usr/bin/env python3
"""Bounded private OAuth callback; stages a candidate, never activates the runtime."""
import argparse
import base64
import datetime as dt
import hashlib
import http.server
import ipaddress
from pathlib import Path
import secrets
import ssl
import time
import urllib.parse
import uuid
from zoneinfo import ZoneInfo

import domusmind_access as access

AUTHORITY = 'domusmind:household-settings'


def binding(directory, runtime_path):
    plan = access.private_read(directory/'activation-plan.json')
    connection = access.private_read(directory/'connection.json')
    runtime = access.private_read(runtime_path)
    # This bootstrap precedes child selection. It cannot certify a configured
    # household zone until the authenticated source returns the actual grant.
    gates = [g for g in access.GATES if g != 'householdTimeZoneEstablished']
    if plan.get('activated') is not False or any(plan.get('gates', {}).get(g) is not True for g in gates):
        raise ValueError('Incomplete activation prerequisites.')
    if not plan.get('productDecisionReference') or not plan.get('timeZoneDecisionReference') or not plan.get('expectedHouseholdTimeZone'):
        raise ValueError('Approved pilot decision and household zone required.')
    ZoneInfo(plan['expectedHouseholdTimeZone'])
    if runtime.get('domusMindAgenda', {}).get('shepherd'):
        raise ValueError('Reconcile and revoke an existing connection before re-enrollment.')
    issuer = access.https(connection['issuer'])
    callback = access.https(plan['redirectUri'])
    if issuer.path != '/' or connection['resource'] != urllib.parse.urljoin(connection['issuer'], 'mcp'):
        raise ValueError('Issuer/resource mismatch.')
    if callback.path != '/domusmind/callback' or callback.port is None:
        raise ValueError('Exact private callback required.')
    # A concrete private IP avoids DNS rebinding and wildcard/public listeners.
    for host in (issuer.hostname, callback.hostname):
        address = ipaddress.ip_address(host)
        if not (address.is_private and not address.is_unspecified and not address.is_multicast):
            raise ValueError('Private addresses required.')
    if connection['clientId'] != 'domusmind-herd-agent' or connection['node'] != 'node-home':
        raise ValueError('Reviewed named integration required.')
    if Path(connection['credentialFile']) != directory/'tokens.json' or (directory/'tokens.json').exists():
        raise ValueError('Dedicated unused token destination required.')
    principal = next(p for p in runtime['principals'] if p.get('name') == 'shepherd' and p.get('kind') == 'agent')
    networks = [ipaddress.ip_network(cidr) for cidr in plan['privateCidrs']]
    if not networks or any(not network.is_private for network in networks):
        raise ValueError('Explicit private client networks required.')
    access.preflight(connection)
    return plan, connection, principal, runtime, callback, networks


def validate_grant(grant, token, expected_zone):
    members = grant['memberIds']
    if (grant.get('integrationName') != 'shepherd' or not grant.get('authorizationId') or
            set(grant['scopes']) != {'mcp.agenda.read'} or
            not isinstance(members, list) or not 1 <= len(members) <= 16 or len(set(members)) != len(members)):
        raise ValueError('Invalid named selected-child grant.')
    if any(uuid.UUID(value).int == 0 for value in [grant['householdId'], *members]):
        raise ValueError('Invalid grant identifiers.')
    if grant.get('householdTimeZone') != expected_zone or grant.get('timeZoneAuthority') != AUTHORITY:
        raise ValueError('Official household timezone is not configured as approved.')
    ZoneInfo(grant['householdTimeZone'])
    expiry = dt.datetime.fromisoformat(grant['expiresAtUtc'].replace('Z', '+00:00'))
    if expiry <= access.now() or expiry > access.now()+dt.timedelta(days=31):
        raise ValueError('Invalid grant expiry.')
    scopes = set(token.get('scope', '').split())
    if (token.get('token_type', '').lower() != 'bearer' or not {'mcp.agenda.read', 'offline_access'} <= scopes or
            scopes-{'mcp.agenda.read', 'offline_access'} or type(token.get('expires_in')) is not int or
            not 0 < token['expires_in'] <= 900):
        raise ValueError('Invalid issued token scope or lifetime.')
    for key in ('access_token', 'refresh_token'):
        value = token.get(key)
        if not isinstance(value, str) or not 0 < len(value) <= 16000 or any(ord(c) < 32 for c in value):
            raise ValueError('Invalid issued credentials.')
    return expiry, scopes


def complete(directory, plan, connection, principal, runtime, verifier, code):
    token = access.request_json(urllib.parse.urljoin(connection['issuer'], 'oauth/token'), dict(
        grant_type='authorization_code', client_id=connection['clientId'], code=code,
        redirect_uri=plan['redirectUri'], code_verifier=verifier, resource=connection['resource']))
    # Never use an adult cookie, browser export, human password or unverified JWT payload.
    bearer = token.get('access_token')
    if not isinstance(bearer, str) or not 0 < len(bearer) <= 16000 or any(ord(c)<32 for c in bearer):
        raise ValueError('Invalid access token.')
    grant = access.request_json(urllib.parse.urljoin(connection['issuer'], 'oauth/herd-grant'),
                                headers={'Authorization': 'Bearer '+bearer})
    expiry, scopes = validate_grant(grant, token, plan['expectedHouseholdTimeZone'])
    connection = dict(connection, householdId=grant['householdId'], memberIds=grant['memberIds'],
                      householdTimeZone=grant['householdTimeZone'], timeZoneAuthority=grant['timeZoneAuthority'])
    # This file is a candidate only. Existing unrelated settings and grants survive.
    runtime.setdefault('domusMindAgenda', {})['shepherd'] = connection
    for capability in access.CAPABILITIES:
        grant_tuple = dict(capability=capability, node=connection['node'], resource='children-agenda', approvalRequired=False)
        if not any(all(g.get(k, False if k == 'approvalRequired' else None) == v for k, v in grant_tuple.items())
                   for g in principal.get('grants', [])):
            principal.setdefault('grants', []).append(grant_tuple)
    access.private_write(directory/'grant.json', grant)
    access.private_write(directory/'connection.json', connection)
    access.private_write(directory/'runtime-candidate.json', runtime)
    access.private_write(directory/'tokens.json', dict(principal='shepherd', issuer=connection['issuer'],
        resource=connection['resource'], clientId=connection['clientId'], householdId=grant['householdId'],
        memberIds=grant['memberIds'], integrationName='shepherd', authorizationId=grant['authorizationId'],
        scope=' '.join(sorted(scopes)), grantExpiresAt=expiry.isoformat(),
        accessExpiresAt=(access.now()+dt.timedelta(seconds=token['expires_in'])).isoformat(),
        accessToken=token['access_token'], refreshToken=token['refresh_token']))
    access.private_write(directory/'enrollment-receipt.json', dict(consentVerified=True, activated=False,
        grantFile='grant.json', officialZoneVerified=True, sourceAuthority=AUTHORITY,
        observedAt=access.now().isoformat(), runtimeCandidate='runtime-candidate.json'))


def serve(directory, runtime_path, certificate, key, lifetime=300):
    plan, connection, principal, runtime, callback, networks = binding(directory, runtime_path)
    if not 1 <= lifetime <= 300:
        raise ValueError('Enrollment window must not exceed five minutes.')
    if (directory/'enrollment-attempt.json').exists():
        raise ValueError('Preserve the previous attempt and revoke any issued grant before retrying.')
    for path in (certificate, key):
        access.private_parent(path)
        if path.is_symlink() or not path.is_file() or path.stat().st_mode & 0o077:
            raise ValueError('Private TLS files required.')
    state, verifier = secrets.token_urlsafe(32), secrets.token_urlsafe(48)
    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b'=').decode()
    fields = dict(client_id=connection['clientId'], response_type='code', redirect_uri=plan['redirectUri'],
        scope=access.SCOPE, resource=connection['resource'], state=state, code_challenge=challenge, code_challenge_method='S256')
    authorization_url = urllib.parse.urljoin(connection['issuer'], 'oauth/authorize')+'?'+urllib.parse.urlencode(fields)
    deadline, consumed, succeeded = time.monotonic()+lifetime, False, False

    class Receiver(http.server.HTTPServer):
        def get_request(self):
            sock, address = super().get_request()
            sock.settimeout(5)
            try:
                if not any(ipaddress.ip_address(address[0]) in network for network in networks):
                    raise ValueError('Client network denied.')
                return context.wrap_socket(sock, server_side=True), address
            except Exception:
                sock.close()
                raise OSError('Enrollment connection rejected.') from None

        def handle_error(self, *_):
            pass  # No callback URL, code, grant, token or exception text in logs.

    class Handler(http.server.BaseHTTPRequestHandler):
        def log_message(self, *_):
            pass

        def reply(self, status, body):
            data = body.encode()
            self.send_response(status)
            self.send_header('Content-Type', 'text/html; charset=utf-8')
            self.send_header('Content-Length', str(len(data)))
            self.send_header('Cache-Control', 'no-store')
            self.send_header('Referrer-Policy', 'no-referrer')
            self.send_header('Content-Security-Policy', "default-src 'none'; frame-ancestors 'none'")
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self):
            nonlocal consumed, succeeded
            if time.monotonic() >= deadline or consumed:
                return self.reply(410, 'This enrollment window is closed.')
            if self.path == '/start':
                import html
                return self.reply(200, '<h1>Authorize Shepherd</h1><p>Sign in privately to DomusMind, confirm the official household time zone, '
                    'and select only the children whose agendas Shepherd may read.</p><a href="'+html.escape(authorization_url, quote=True)+'">Continue to DomusMind</a>')
            uri = urllib.parse.urlsplit(self.path)
            try:
                if uri.path != callback.path or len(uri.query) > 4096:
                    raise ValueError('Invalid callback.')
                values = urllib.parse.parse_qs(uri.query, strict_parsing=True, max_num_fields=4)
                if set(values)-{'state', 'code', 'iss'} or any(len(v) != 1 for v in values.values()):
                    raise ValueError('Invalid callback fields.')
                if not secrets.compare_digest(values.get('state', [''])[0], state):
                    raise ValueError('Invalid state.')
                if values.get('iss', [connection['issuer']]) != [connection['issuer']] or not values.get('code'):
                    raise ValueError('Invalid issuer or code.')
            except (ValueError, KeyError, TypeError):
                return self.reply(400, 'Authorization callback rejected.')
            consumed = True  # Never exchange the same code twice, including after failure.
            access.private_write(directory/'enrollment-attempt.json', dict(
                observedAt=access.now().isoformat(), callbackConsumed=True, succeeded=False))
            try:
                complete(directory, plan, connection, principal, runtime, verifier, values['code'][0])
                succeeded = True
                self.reply(200, 'Delegated authorization saved privately. Runtime activation and the supervised read/revocation test are still pending.')
            except Exception:
                self.reply(400, 'Enrollment could not be completed. Revoke the attempted Shepherd grant in DomusMind before retrying. No runtime was activated.')

    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.minimum_version = ssl.TLSVersion.TLSv1_2
    context.load_cert_chain(certificate, key)
    with Receiver((callback.hostname, callback.port), Handler) as server:
        server.timeout = 1
        print('Private one-use enrollment window ready at '+urllib.parse.urlunsplit((callback.scheme, callback.netloc, '/start', '', '')), flush=True)
        while time.monotonic() < deadline and not consumed:
            server.handle_request()
    return succeeded


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--directory', required=True, type=Path)
    parser.add_argument('--runtime-config', required=True, type=Path)
    parser.add_argument('--certificate', required=True, type=Path)
    parser.add_argument('--key', required=True, type=Path)
    args = parser.parse_args()
    try:
        return 0 if serve(args.directory.absolute(), args.runtime_config.absolute(), args.certificate.absolute(), args.key.absolute()) else 1
    except Exception:
        print('Enrollment blocked. Check the private prerequisites; no runtime was activated.')
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
