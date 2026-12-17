#!/usr/bin/env python3
"""Operator-owned incident scheduler; agents retain independent kernel grants."""
import argparse
import fcntl
import ipaddress
import json
import os
from pathlib import Path
import stat
import time
import urllib.parse
import urllib.request
import uuid

import maintenance_monitor as monitor
import telegram_notifications as telegram


def load_config(path):
    value = telegram.read_private(Path(path))
    if set(value) != {'version', 'stateDirectory', 'suricataUrl', 'castorUrl', 'cleanupPolicyFile',
                      'telegramConfigFile', 'cleanupEnabled', 'monitorPolicy'} or value['version'] != 1:
        raise ValueError('Invalid maintenance configuration')
    if type(value['cleanupEnabled']) is not bool:
        raise ValueError('Explicit cleanup activation required')
    for key in ('stateDirectory', 'cleanupPolicyFile', 'telegramConfigFile'):
        if not Path(value[key]).is_absolute():
            raise ValueError('Absolute private operator paths required')
    for key in ('suricataUrl', 'castorUrl'):
        url = urllib.parse.urlsplit(value[key])
        address = ipaddress.ip_address(url.hostname)
        if url.scheme != 'http' or not (address.is_loopback or address in ipaddress.ip_network('192.168.0.0/16')) or url.path or url.query or url.fragment or url.username:
            raise ValueError('Fixed private agent endpoint required')
    monitor.incidents({'filesystems': []}, value['monitorPolicy'])
    return value


def request_json(url, payload):
    request = urllib.request.Request(url, data=json.dumps(payload).encode(), headers={'Content-Type': 'application/json'})
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), telegram.NoRedirect())
    with opener.open(request, timeout=190) as response:
        raw = response.read(65537)
    if len(raw) > 65536:
        raise ValueError('Agent receipt exceeds limit')
    value = json.loads(raw)
    if not isinstance(value, dict):
        raise ValueError('Invalid agent receipt')
    return value


def cleanup_ready(policy, snapshot, now):
    if policy.get('version') != 1 or policy.get('enabled') is not True:
        return False
    condition = policy['pressure']
    key = 'inode_used_percent' if condition['resource'] == 'inodes' else 'used_percent'
    if not any(row['path'] == condition['path'] and row[key] is not None and row[key] >= condition['usedPercent'] for row in snapshot['filesystems']):
        return False
    # This is an inexpensive wake-up filter, not cleanup authorization. The
    # gateway's fixed helper rechecks every entry, reference, limit and policy.
    for rule in policy['roots']:
        try:
            info = Path(rule['path']).lstat()
            if stat.S_ISDIR(info.st_mode) and info.st_uid == os.getuid() and max(info.st_mtime, info.st_ctime) <= now - rule['retentionSeconds']:
                with os.scandir(rule['path']) as entries:
                    if next(entries, None) is not None:
                        return True
        except FileNotFoundError:
            continue
    return False


def notification_text(cycle):
    outcome = cycle.get('cleanup')
    if outcome:
        data = (outcome.get('cleanup') or {}).get('data')
        if data and data.get('status') in ('completed', 'partial'):
            count = data['removedEntries']; size = data['removedBytes'] / 1024 ** 3
            before = next(row for row in data['before']['filesystems'] if row['path'] == '/tmp')
            after = next(row for row in data.get('after', data['before'])['filesystems'] if row['path'] == '/tmp')
            root = next(row for row in data.get('after', data['before'])['filesystems'] if row['path'] == '/')
            qualifier = 'terminado su plan acotado' if data['status'] == 'completed' else 'detenido una limpieza parcial'
            return (f'🦫 Castor Bastion ha {qualifier}: {count:,} entradas de cachés temporales retiradas '
                    f'({size:.2f} GiB asignados).\n'
                    f'Inodos de /tmp: {before["inodeUsedPercent"]:.1f}% → {after["inodeUsedPercent"]:.1f}%; '
                    f'{after["availableInodes"]:,} disponibles.\n'
                    f'Raíz: {root["availableBytes"] / 1024 ** 3:.2f} GiB disponibles. '
                    + ('Persiste presión; hace falta revisar más candidatos.' if data.get('pressureRemains') else 'La condición de limpieza ha remitido.'))
        return '🦫 Castor Bastion no ha confirmado ninguna limpieza. El plan quedó bloqueado o sin candidatos; revisa el registro privado.'
    if cycle.get('cleanupError'):
        return '🦫 Castor Bastion no devolvió un resultado verificable. Operación incierta: se bloquean nuevas limpiezas hasta revisión.'
    events = cycle['events']
    if events and all(event['transition'] == 'recovered' for event in events):
        return '🐾 Suri: las condiciones de almacenamiento notificadas han remitido en la última comprobación local.'
    rows = cycle['snapshot']['filesystems']
    detail = '\n'.join(f'{r["path"]}: {r["available_bytes"] / 1024 ** 3:.2f} GiB disponibles; inodos {r["inode_used_percent"]:.1f}% usados.' for r in rows if r['inode_used_percent'] is not None)
    analysis = 'Suri ha completado el análisis.' if cycle.get('analysisSucceeded') else 'El análisis de Suri está pendiente o ha fallado.'
    return f'🐾 Suri: cambio en la presión de almacenamiento. {analysis}\n{detail}\nNo hay limpieza confirmada para este aviso.'


def tick(config, state, save, sample=monitor.sample, request=request_json, clock=time.time):
    if sum(notice['status'] != 'accepted' for notice in state.get('notifications', [])) >= 16:
        raise ValueError('Notification backlog needs operator review before new external effects')
    now = clock(); snapshot = sample(('/', '/tmp'))
    pressure, events = monitor.reconcile(state.get('pressure'), monitor.incidents(snapshot, config['monitorPolicy']), now)
    state['pressure'] = pressure
    state['lastObservedAt'] = now
    cycle = {'id': uuid.uuid4().hex, 'at': now, 'snapshot': snapshot, 'events': events}
    def reserve_notice():
        notices = state.setdefault('notifications', [])
        if any(notice['id'] == cycle['id'] for notice in notices):
            return
        if len(notices) >= 16:
            notices[:] = [notice for notice in notices if notice['status'] != 'accepted']
        if len(notices) >= 16:
            raise ValueError('Notification backlog needs operator review')
        notices.append({'id': cycle['id'], 'status': 'building', 'text': 'Maintenance cycle reserved.'})
        state['lastCycle'] = cycle
    if events:
        reserve_notice()
    save(state)  # Reserve the cycle and its notification before external effects.
    actionable = [event for event in events if event['analysis_eligible']]
    if actionable:
        prompt = ('Assess this new or escalated Bastion storage incident using your authorized reads. '
                  'Give a concise Spanish assessment, distinguish disk bytes from inodes, '
                  'and report remaining pressure. You do not execute cleanup. Observed local counters: '
                  + json.dumps(snapshot, separators=(',', ':')))
        try:
            assessment = request(config['suricataUrl'] + '/api/chat',
                                 {'message': prompt, 'requestId': 'maintenance-' + cycle['id'], 'retainPublicQuery': True})
            if not isinstance(assessment.get('answer'), str) or not assessment['answer'].strip():
                raise ValueError('Missing Suricata assessment')
            cycle['analysisSucceeded'] = True
            cycle['analysisExecutionId'] = assessment.get('executionId')
        except (OSError, ValueError, telegram.NotificationError):
            cycle['analysisSucceeded'] = False
        monitor.mark_analysis(pressure, [e['key'] for e in actionable], cycle['analysisSucceeded'], clock())
        save(state)
    analysis_available = bool(pressure['active']) and all(row.get('analysis_status') == 'succeeded' for row in pressure['active'].values())
    if config['cleanupEnabled'] and analysis_available and not state.get('cleanupUncertain') and now >= state.get('lastCleanupAttemptAt', -21600) + 21600:
        policy = telegram.read_private(Path(config['cleanupPolicyFile']))
        if cleanup_ready(policy, snapshot, now):
            reserve_notice()
            state['lastCleanupAttemptAt'] = now
            # A request without an acknowledged receipt must not be automatically
            # replayed with a new run ID, even after the ordinary cooldown.
            state['cleanupUncertain'] = True
            save(state)
            try:
                outcome = request(config['castorUrl'] + '/api/maintenance', {'eventId': 'maintenance-' + cycle['id']})
                plan = outcome.get('plan', {})
                cleanup = outcome.get('cleanup')
                if plan.get('status') != 'Executed' or not isinstance(plan.get('data'), dict):
                    raise ValueError('Unverified maintenance plan')
                if plan['data'].get('status') == 'planned':
                    if not isinstance(cleanup, dict) or cleanup.get('status') != 'Executed' or not isinstance(cleanup.get('data'), dict):
                        raise ValueError('Unverified cleanup receipt')
                cycle['cleanup'] = outcome
                state['cleanupUncertain'] = bool(cleanup and cleanup.get('data', {}).get('status') == 'partial')
            except (OSError, ValueError, telegram.NotificationError):
                cycle['cleanupError'] = 'receipt-unavailable'
            save(state)
    if events or 'cleanup' in cycle or 'cleanupError' in cycle:
        notice = next(row for row in state['notifications'] if row['id'] == cycle['id'])
        notice.update(status='pending', text=notification_text(cycle))
        save(state)
    return cycle


def deliver(config, state, save, sender=None):
    if sender is None:
        def sender(text):
            pairing = telegram.read_config(Path(config['telegramConfigFile']))
            return telegram.send(pairing, telegram.Telegram(pairing['botToken']), text)
    for notice in state.get('notifications', []):
        if notice['status'] == 'building':
            cycle = state.get('lastCycle')
            if cycle and cycle['id'] == notice['id']:
                if state.get('cleanupUncertain') and 'cleanup' not in cycle:
                    cycle['cleanupError'] = 'interrupted-receipt-unavailable'
                notice['text'] = '🐾 Ciclo interrumpido; estado confirmado al recuperar:\n' + notification_text(cycle)
            else:
                notice['text'] = '🐾 Ciclo de mantenimiento interrumpido; revisa el registro privado. No se confirma ninguna limpieza.'
            notice['status'] = 'pending'
            save(state)
        if notice['status'] == 'sending':
            notice['status'] = 'uncertain'
            save(state)
        if notice['status'] != 'pending':
            continue
        notice['status'] = 'sending'; save(state)
        try:
            message_id = sender(notice['text'])
            if type(message_id) is not int or message_id <= 0:
                raise ValueError('Unacknowledged Telegram result')
            notice['messageId'] = message_id
            notice['status'] = 'accepted'
        except (OSError, ValueError, telegram.NotificationError):
            notice['status'] = 'uncertain'
        save(state)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--config', required=True)
    args = parser.parse_args()
    config = load_config(args.config)
    folder = Path(config['stateDirectory']); folder.mkdir(parents=True, mode=0o700, exist_ok=True)
    metadata = folder.lstat()
    if not stat.S_ISDIR(metadata.st_mode) or metadata.st_uid != os.getuid() or metadata.st_mode & 0o077:
        raise ValueError('Private operator state directory required')
    lock = os.open(folder / 'monitor.lock', os.O_WRONLY | os.O_CREAT | os.O_NOFOLLOW, 0o600)
    with os.fdopen(lock, 'w') as stream:
        fcntl.flock(stream, fcntl.LOCK_EX | fcntl.LOCK_NB)
        path = folder / 'monitor.json'
        state = telegram.read_private(path) if path.exists() else {'version': 1}
        if state.get('version') != 1:
            raise ValueError('Unsupported maintenance state')
        save = lambda value: monitor.save_state(path, value)
        deliver(config, state, save)
        tick(config, state, save)
        deliver(config, state, save)
    print('Local maintenance tick completed; private evidence updated.')


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, telegram.NotificationError):
        raise SystemExit('Maintenance tick failed; inspect private state and configuration.')
