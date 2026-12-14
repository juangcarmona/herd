#!/usr/bin/env python3
"""Supervised mobile HA authorization on a private LAN/VPN; never activates services."""
import argparse
import datetime as dt
import hashlib
import html
from http.cookies import SimpleCookie
import http.server
import ipaddress
import json
import os
from pathlib import Path
import re
import secrets
import ssl
import time
import urllib.parse
import urllib.request

from provision_home_assistant import NoRedirect


def private_address(host):
    address = ipaddress.ip_address(host)
    return any(address in ipaddress.ip_network(cidr) for cidr in
               ('127.0.0.0/8', '10.0.0.0/8', '172.16.0.0/12', '192.168.0.0/16', '::1/128'))


def root_url(value):
    uri = urllib.parse.urlsplit(value)
    if (uri.scheme not in ('http', 'https') or uri.username or uri.password or uri.query or uri.fragment
            or uri.path != '/' or not uri.hostname or not private_address(uri.hostname)):
        raise ValueError('An exact private root URL is required.')
    return uri


def write(path, data):
    with open(path, 'x', opener=lambda name, flags: os.open(name, flags, 0o600)) as stream:
        json.dump(data, stream, indent=2)


def request_json(endpoint, path, fields=None, token=None):
    data = urllib.parse.urlencode(fields).encode() if fields is not None else None
    headers = {'Authorization': 'Bearer ' + token} if token else {}
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())
    try:
        with opener.open(urllib.request.Request(endpoint + path, data=data, headers=headers), timeout=10) as response:
            raw = response.read(65537)
            if len(raw) > 65536:
                raise ValueError('Oversized source response.')
            return json.loads(raw)
    except urllib.error.HTTPError as error:
        error.close()
        raise ValueError('Home Assistant rejected the request.') from None


def issued_tokens(response, node, connection, client_id):
    for key in ('access_token', 'refresh_token'):
        value = response.get(key)
        if not isinstance(value, str) or not re.fullmatch(r'[A-Za-z0-9_.~-]{1,8192}', value):
            raise ValueError('Invalid issued credential.')
    seconds = response.get('expires_in')
    if str(response.get('token_type', '')).lower() != 'bearer' or type(seconds) is not int or not 1 <= seconds <= 86400:
        raise ValueError('Invalid issued lifetime or token type.')
    now = dt.datetime.now(dt.timezone.utc)
    return dict(node=node, endpoint=connection['endpoint'], clientId=client_id, entityIds=connection['entityIds'],
                expiresAt=(now + dt.timedelta(days=30)).isoformat(),
                accessExpiresAt=(now + dt.timedelta(seconds=seconds)).isoformat(),
                accessToken=response['access_token'], refreshToken=response['refresh_token'])


class Enrollment:
    def __init__(self, runtime, node, directory, callback_root, lifetime=1800):
        if not 30 <= lifetime <= 1800:
            raise ValueError('Use a window from 30 seconds to 30 minutes.')
        self.callback = root_url(callback_root)
        self.runtime_bytes = runtime.read_bytes()
        self.runtime = json.loads(self.runtime_bytes)
        self.node = node
        self.connection = self.runtime['homeAssistant'][node]
        root_url(self.connection['endpoint'])
        entities = self.connection['entityIds']
        if (not isinstance(entities, list) or not 1 <= len(entities) <= 64 or
                len(set(entities)) != len(entities) or any(not re.fullmatch(r'sensor\.[a-z0-9_]{1,120}', e) for e in entities)):
            raise ValueError('An explicit sensor scope is required.')
        # Reject symlinks before resolving, and never write operator data under a checkout.
        absolute = directory.absolute()
        for parent in (absolute, *absolute.parents):
            if parent.is_symlink() or (parent / '.git').exists():
                raise ValueError('Use private storage outside Git without symlinks.')
        self.directory = absolute
        self.directory.mkdir(mode=0o700)  # Existing directories are never overwritten.
        self.state, self.browser, self.entry = (secrets.token_urlsafe(32) for _ in range(3))
        self.deadline = time.monotonic() + lifetime
        self.started = self.consumed = self.done = False
        self.url = callback_root
        self.lifetime = lifetime

    def complete(self, code):
        response = request_json(self.connection['endpoint'], 'auth/token', dict(
            grant_type='authorization_code', client_id=self.url, code=code))
        tokens = issued_tokens(response, self.node, self.connection, self.url)
        # Persist an issued grant even if verification fails, so the operator can revoke it.
        write(self.directory / 'tokens.json', tokens)
        write(self.directory / 'issued.json', dict(activated=False, tokenIssued=True, clientId=self.url,
              expiresAt=tokens['expiresAt'], source='Home Assistant authorization-code exchange'))
        entity = self.connection['entityIds'][0]
        state = request_json(self.connection['endpoint'], 'api/states/' + entity, token=tokens['accessToken'])
        if not isinstance(state, dict) or state.get('entity_id') != entity or not isinstance(state.get('state'), str):
            raise ValueError('The permitted source state could not be verified.')
        self.connection['tokenEnvironment'] = None
        self.connection['credentialFile'] = str(self.directory / 'tokens.json')
        write(self.directory / 'runtime.candidate.json', self.runtime)
        write(self.directory / 'receipt.json', dict(activated=False, stateReadVerified=True,
              registryReadVerified=False, node=self.node, entityCount=len(self.connection['entityIds']),
              runtimeSha256=hashlib.sha256(self.runtime_bytes).hexdigest(),
              runtimeCandidate='runtime.candidate.json', credentialFile='tokens.json', clientId=self.url))

    def handler(self):
        enrollment = self

        class Handler(http.server.BaseHTTPRequestHandler):
            def log_message(self, *_):
                pass  # Callback codes, cookies and one-use links must never be logged.

            def reply(self, status, message, form=False, cookie=False, location=None):
                body = ('<!doctype html><html lang="en"><meta charset="utf-8">'
                        '<meta name="viewport" content="width=device-width, initial-scale=1">'
                        '<title>Shepherd · Home Assistant</title><style>'
                        'body{font:1.15rem/1.6 system-ui;background:#f4f7f5;color:#182a23;margin:0;padding:1.5rem}'
                        'main{max-width:36rem;margin:2rem auto}h1{line-height:1.2}button{font:inherit;'
                        'background:#256b4b;color:white;border:0;border-radius:.5rem;padding:1rem;width:100%;cursor:pointer}'
                        'button:focus-visible{outline:3px solid #182a23;outline-offset:3px}</style><main>'
                        '<h1>Connect Shepherd to Home Assistant</h1><p>' + html.escape(message) + '</p>')
                if form:
                    body += ('<p>Home Assistant grants the permissions of your signed-in account. '
                             'Herd will permit only discovery and readings for ' + str(len(enrollment.connection['entityIds'])) +
                             ' configured sensors. Device actions remain unavailable.</p>'
                             '<p>Sign in on Home Assistant. Your password stays there; the gateway stores the returned '
                             'credential privately and accepts it for up to 30 days. Revoke this session in your Home Assistant profile. '
                             'This step does not activate the running agents.</p>'
                             '<form method="post" action="/authorize"><input type="hidden" name="state" value="' +
                             enrollment.state + '"><button>Continue to Home Assistant</button></form>')
                raw = (body + '</main></html>').encode()
                self.send_response(status)
                self.send_header('Content-Type', 'text/html; charset=utf-8')
                self.send_header('Content-Length', str(len(raw)))
                self.send_header('Cache-Control', 'no-store')
                # Preserve the same-origin form Origin header while suppressing cross-origin referrers.
                self.send_header('Referrer-Policy', 'same-origin')
                ha = urllib.parse.urlsplit(enrollment.connection['endpoint'])
                self.send_header('Content-Security-Policy', "default-src 'none'; style-src 'unsafe-inline'; form-action 'self' " +
                                 ha.scheme + '://' + ha.netloc + "; frame-ancestors 'none'")
                self.send_header('X-Content-Type-Options', 'nosniff')
                if cookie:
                    secure = '; Secure' if enrollment.callback.scheme == 'https' else ''
                    self.send_header('Set-Cookie', 'herd_ha_enrollment=' + enrollment.browser + '; HttpOnly; SameSite=Lax; Path=/; Max-Age=' + str(enrollment.lifetime) + secure)
                if location:
                    self.send_header('Location', location)
                self.end_headers()
                self.wfile.write(raw)

            def allowed(self):
                return (time.monotonic() < enrollment.deadline and not enrollment.done and
                        self.headers.get('Host') == enrollment.callback.netloc and private_address(self.client_address[0]))

            def session(self):
                cookie = SimpleCookie()
                try:
                    cookie.load(self.headers.get('Cookie', ''))
                    return secrets.compare_digest(cookie['herd_ha_enrollment'].value, enrollment.browser)
                except (KeyError, ValueError):
                    return False

            def do_GET(self):
                if not self.allowed():
                    self.reply(403, 'This authorization window is unavailable. Request a new link.')
                    return
                if self.path == '/' + enrollment.entry and not enrollment.started:
                    self.reply(200, 'Authorize one supervised sensor-reading connection over your trusted LAN or VPN.', form=True, cookie=True)
                    return
                uri = urllib.parse.urlsplit(self.path)
                fields = urllib.parse.parse_qs(uri.query, max_num_fields=8)
                if (uri.path != '/callback' or not enrollment.started or enrollment.consumed or not self.session() or
                        len(fields.get('state', [])) != 1 or
                        not secrets.compare_digest(fields['state'][0], enrollment.state) or
                        len(fields.get('code', [])) != 1 or not 1 <= len(fields['code'][0]) <= 4096):
                    self.reply(403, 'Authorization was not accepted. Return to the private invitation or request a new link.')
                    return
                enrollment.consumed = True  # Never exchange the same callback twice.
                try:
                    enrollment.complete(fields['code'][0])
                    self.reply(200, 'Authorization received and one permitted sensor checked. You can return to the conversation. The running agents have not been changed.')
                except Exception:
                    self.reply(502, 'Verification did not finish. The running agents have not been changed. If Home Assistant created a session, revoke it in your profile before retrying.')
                finally:
                    enrollment.done = True

            def do_POST(self):
                if (not self.allowed() or self.path != '/authorize' or not self.session() or enrollment.started or
                        self.headers.get('Origin') != enrollment.url.rstrip('/') or
                        self.headers.get('Content-Type') != 'application/x-www-form-urlencoded'):
                    self.reply(403, 'Authorization request rejected.')
                    return
                try:
                    length = int(self.headers.get('Content-Length', '0'))
                    if not 1 <= length <= 1024:
                        raise ValueError()
                    fields = urllib.parse.parse_qs(self.rfile.read(length).decode(), max_num_fields=2)
                    if fields.get('state') != [enrollment.state]:
                        raise ValueError()
                except (ValueError, UnicodeError):
                    self.reply(400, 'Invalid authorization request.')
                    return
                enrollment.started = True
                location = enrollment.connection['endpoint'] + 'auth/authorize?' + urllib.parse.urlencode(dict(
                    client_id=enrollment.url, redirect_uri=enrollment.url + 'callback', response_type='code', state=enrollment.state))
                self.reply(303, 'Continue on Home Assistant.', location=location)

        return Handler


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--runtime', type=Path, required=True)
    parser.add_argument('--node', required=True)
    parser.add_argument('--directory', type=Path, required=True)
    parser.add_argument('--callback-root', required=True)
    parser.add_argument('--certificate', type=Path)
    parser.add_argument('--key', type=Path)
    parser.add_argument('--lifetime', type=int, default=1800)
    args = parser.parse_args()
    try:
        enrollment = Enrollment(args.runtime, args.node, args.directory, args.callback_root, args.lifetime)
        with http.server.HTTPServer((enrollment.callback.hostname, enrollment.callback.port or (443 if enrollment.callback.scheme == 'https' else 80)), enrollment.handler()) as server:
            server.timeout = 1
            if enrollment.callback.scheme == 'https':
                context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
                context.load_cert_chain(args.certificate, args.key)
                server.socket = context.wrap_socket(server.socket, server_side=True)
            def quiet_error(*_):
                pass
            server.handle_error = quiet_error
            # Bound slow/incomplete client requests without keeping the invitation open indefinitely.
            server.get_request_original = server.get_request
            def get_request():
                sock, address = server.get_request_original()
                sock.settimeout(10)
                return sock, address
            server.get_request = get_request
            print(enrollment.url + enrollment.entry, flush=True)
            while time.monotonic() < enrollment.deadline and not enrollment.done:
                server.handle_request()
        return 0 if (enrollment.directory / 'receipt.json').exists() else 1
    except (OSError, ValueError, KeyError, TypeError):
        print('Enrollment could not start or finish. Check the private configuration; no services were activated.')
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
