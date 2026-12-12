#!/usr/bin/env python3
"""Operator-owned, send-only Telegram notifications; no agent tools or commands."""
import argparse
from datetime import datetime, timezone
import getpass
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import stat
import sys
import tempfile
import time
import urllib.error
import urllib.request


CONFIG = Path.home() / '.config/herd/telegram/config.json'
STATE = Path.home() / '.local/state/herd-runtime/telegram/delivery.json'
REPORT = Path.home() / '.local/state/herd-runtime/assessments/suricata-latest.json'


class NotificationError(Exception):
    """Safe operator-facing error: never include HTTP URLs, tokens or responses."""


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise NotificationError('Telegram redirect refused.')


class Telegram:
    def __init__(self, token):
        if not isinstance(token, str) or not re.fullmatch(r'[0-9]+:[A-Za-z0-9_-]{20,}', token):
            raise NotificationError('Invalid bot token format.')
        self.token = token
        self.opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())

    def call(self, method, **arguments):
        request = urllib.request.Request(
            f'https://api.telegram.org/bot{self.token}/{method}',
            data=json.dumps(arguments).encode(), headers={'Content-Type': 'application/json'})
        try:
            with self.opener.open(request, timeout=35) as response:
                raw = response.read(2_000_001)
            if len(raw) > 2_000_000:
                raise NotificationError('Telegram response exceeded the size limit.')
            value = json.loads(raw)
        except urllib.error.HTTPError as error:
            raise NotificationError(f'Telegram request failed (HTTP {error.code}).') from None
        except (OSError, ValueError):
            raise NotificationError('Telegram request failed; check connectivity and bot configuration.') from None
        if not isinstance(value, dict) or value.get('ok') is not True or 'result' not in value:
            raise NotificationError('Telegram rejected the request.')
        return value['result']


def read_private(path):
    """Open without following a final symlink and reject shared credentials/state."""
    try:
        descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
        with os.fdopen(descriptor) as source:
            info = os.fstat(source.fileno())
            if (not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid()
                    or stat.S_IMODE(info.st_mode) & 0o077):
                raise NotificationError('Private configuration/state must be operator-owned and mode 0600.')
            raw = source.read(32_769)
            if len(raw) > 32_768:
                raise NotificationError('Private configuration/state exceeded the size limit.')
            return json.loads(raw)
    except (OSError, ValueError):
        raise NotificationError('Cannot read private configuration/state.') from None


def write_private(path, value):
    path.parent.mkdir(parents=True, mode=0o700, exist_ok=True)
    directory = path.parent.lstat()
    if (not stat.S_ISDIR(directory.st_mode) or directory.st_uid != os.getuid()
            or stat.S_IMODE(directory.st_mode) & 0o077):
        raise NotificationError('Private storage directory must be operator-owned and mode 0700.')
    descriptor, temporary = tempfile.mkstemp(prefix='.telegram-', dir=path.parent)
    try:
        with os.fdopen(descriptor, 'w') as output:
            json.dump(value, output)
            output.write('\n')
            output.flush()
            os.fsync(output.fileno())
        os.replace(temporary, path)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def read_config(path):
    config = read_private(path)
    if (not isinstance(config, dict) or config.get('version') != 1
            or type(config.get('chatId')) is not int or config['chatId'] >= 0
            or type(config.get('pairedAt')) is not int or config['pairedAt'] <= 0):
        raise NotificationError('Invalid Telegram group configuration.')
    return config


def matching_group(update, command, started):
    message = update.get('message', {})
    chat = message.get('chat', {})
    sender = message.get('from', {})
    if (message.get('text') != command or message.get('date', 0) < started
            or chat.get('type') not in ('group', 'supergroup') or chat.get('username')
            or type(chat.get('id')) is not int or chat['id'] >= 0
            or type(sender.get('id')) is not int or sender['id'] <= 0 or sender.get('is_bot') is not False
            or message.get('sender_chat') or message.get('forward_origin')):
        return None
    return chat, sender['id']


def pair(config_path, token, timeout=600):
    if config_path.exists() or config_path.is_symlink():
        raise NotificationError('Configuration already exists; preserve it before explicitly pairing a new group.')
    client = Telegram(token)
    bot = client.call('getMe')
    if (bot.get('is_bot') is not True or not bot.get('username')
            or bot.get('can_read_all_group_messages') is True):
        raise NotificationError('Use a dedicated bot with group privacy enabled.')
    if client.call('getWebhookInfo').get('url'):
        raise NotificationError('This bot already has a webhook; use a dedicated bot.')
    started = int(time.time())
    command = f'/herd_pair@{bot["username"]} {secrets.token_urlsafe(18)}'
    print(f'In the target private group, send this exact command:\n{command}', flush=True)
    offset = 0
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        updates = client.call('getUpdates', offset=offset, timeout=20, allowed_updates=['message'])
        for update in updates:
            offset = max(offset, update['update_id'] + 1)
            match = matching_group(update, command, started)
            if match is None:
                continue
            chat, sender_id = match
            current = client.call('getChat', chat_id=chat['id'])
            if current.get('username') or current.get('type') not in ('group', 'supergroup'):
                raise NotificationError('Pairing requires a private group.')
            member = client.call('getChatMember', chat_id=chat['id'], user_id=bot['id'])
            if member.get('status') != 'member':
                raise NotificationError('Add the bot as an ordinary group member, without administrator rights.')
            config = {'version': 1, 'botToken': token, 'chatId': chat['id'],
                      'pairedBy': sender_id, 'pairedAt': int(time.time())}
            write_private(config_path, config)
            print('Private group paired. Sending the connection test.', flush=True)
            send(config, client, '🐾 Herd conectado. Este grupo puede recibir avisos. '
                 'Esta conexión solo envía notificaciones; no ejecuta órdenes sobre las casas.')
            print('Telegram accepted the connection test; confirm receipt in the group.', flush=True)
            return
    raise NotificationError('Pairing expired; run pairing again to generate a fresh command.')


def send(config, client, text):
    # A supergroup keeps its ID when made public: pairing alone is not enough.
    chat = client.call('getChat', chat_id=config['chatId'])
    if (not isinstance(chat, dict) or chat.get('id') != config['chatId']
            or chat.get('type') not in ('group', 'supergroup')
            or chat.get('username') or chat.get('active_usernames')):
        raise NotificationError('The paired destination must still be a private group.')
    result = client.call('sendMessage', chat_id=config['chatId'], text=text,
                         link_preview_options={'is_disabled': True})
    if (not isinstance(result, dict) or type(result.get('message_id')) is not int
            or result.get('chat', {}).get('id') != config['chatId']):
        raise NotificationError('Telegram did not confirm delivery to the paired group.')
    return result['message_id']


def deliver_assessment(config, client, report_path, state_path):
    """Forward only a new post-pairing report. A timer may retry failed sends."""
    if not report_path.exists():
        print('No assessment available.')
        return
    with report_path.open('rb') as source:
        info = os.fstat(source.fileno())
        if info.st_mtime < config['pairedAt']:
            print('Waiting for the first assessment after pairing.')
            return
        raw = source.read(1_000_001)
    if len(raw) > 1_000_000:
        raise NotificationError('Assessment exceeded the size limit.')
    digest = hashlib.sha256(raw + str(info.st_mtime_ns).encode() + str(config['chatId']).encode()).hexdigest()
    if state_path.exists() and read_private(state_path).get('digest') == digest:
        print('Assessment already delivered.')
        return
    try:
        value = json.loads(raw)
        answer = value['answer']
        if not isinstance(answer, str) or not answer.strip():
            raise ValueError()
    except (ValueError, KeyError, TypeError):
        raise NotificationError('Assessment has no valid answer.') from None
    # Leave room for the header within Telegram's UTF-16 message length budget.
    answer = answer.encode('utf-16-le')[:6800].decode('utf-16-le', errors='ignore')
    timestamp = datetime.fromtimestamp(info.st_mtime, timezone.utc).strftime('%Y-%m-%d %H:%M UTC')
    text = f'🐾 Herd · Suricata\nAssessment: {timestamp}\nModel-generated assessment; observations may be cached.\n\n{answer}'
    message_id = send(config, client, text)
    write_private(state_path, {'digest': digest, 'messageId': message_id})
    print('Telegram accepted the new Suricata assessment.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['pair', 'test', 'assessment'])
    parser.add_argument('--config', type=Path, default=CONFIG)
    parser.add_argument('--state', type=Path, default=STATE)
    parser.add_argument('--report', type=Path, default=REPORT)
    parser.add_argument('--token-file', type=Path,
                        help='Pair using an operator-owned mode-0600 JSON file containing botToken.')
    args = parser.parse_args()
    try:
        if args.action == 'pair':
            token = (read_private(args.token_file)['botToken'] if args.token_file
                     else getpass.getpass('Telegram bot token (hidden): '))
            pair(args.config, token)
        else:
            config = read_config(args.config)
            client = Telegram(config.get('botToken'))
            if args.action == 'test':
                send(config, client, '🐾 Prueba de avisos de Herd. Conexión con el grupo operativa.')
                print('Telegram accepted the test message.')
            else:
                deliver_assessment(config, client, args.report, args.state)
    except (NotificationError, OSError):
        # Do not let urllib exceptions or paths leak credential-bearing URLs.
        print('Telegram notification failed. Check private configuration, pairing and connectivity.', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
