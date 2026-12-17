"""Small local pressure observations and durable incident transitions.

This module does not run models, scan directories, send messages or perform repairs.
The caller serializes access to its state and records analysis outcomes explicitly.
"""
import copy
import json
import math
import os
from pathlib import Path
import stat
import tempfile
import time


DEFAULT_POLICY = {
    'disk_warning_percent': 80,
    'disk_critical_percent': 90,
    'inode_warning_percent': 75,
    'inode_critical_percent': 90,
    'disk_min_available_bytes': 0,
    'disk_critical_available_bytes': 0,
}


def sample(paths=('/', '/tmp')):
    """Read filesystem counters, MemAvailable and load without traversing files."""
    snapshot = {'observed_at': time.time(), 'filesystems': [], 'host': {}}
    for path in dict.fromkeys(map(os.fspath, paths)):
        counters = os.statvfs(path)
        total = counters.f_blocks * counters.f_frsize
        available = counters.f_bavail * counters.f_frsize
        used = (counters.f_blocks - counters.f_bfree) * counters.f_frsize
        # Match df's usable-space percentage while retaining the distinct raw counts.
        usable = used + available
        inodes_used = counters.f_files - counters.f_ffree
        snapshot['filesystems'].append({
            'path': path, 'total_bytes': total, 'available_bytes': available,
            'used_bytes': used, 'used_percent': 100 * used / usable if usable else None,
            'total_inodes': counters.f_files, 'available_inodes': counters.f_favail,
            'used_inodes': inodes_used,
            'inode_used_percent': 100 * inodes_used / counters.f_files if counters.f_files else None,
        })
    with open('/proc/meminfo', encoding='ascii') as source:
        for line in source:
            name, _, value = line.partition(':')
            if name in ('MemTotal', 'MemAvailable'):
                snapshot['host'][{'MemTotal': 'memory_total_bytes',
                                  'MemAvailable': 'memory_available_bytes'}[name]] = int(value.split()[0]) * 1024
    snapshot['host'].update(zip(('load_1m', 'load_5m', 'load_15m'), os.getloadavg()))
    return snapshot


def _policy(policy):
    if set(policy) - set(DEFAULT_POLICY):
        raise ValueError('Unknown pressure policy setting')
    values = DEFAULT_POLICY | policy
    for key, value in values.items():
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value < 0:
            raise ValueError(f'Invalid pressure policy: {key}')
        if key.endswith('_percent') and value > 100:
            raise ValueError(f'Invalid pressure percentage: {key}')
    for resource in ('disk', 'inode'):
        if values[f'{resource}_warning_percent'] > values[f'{resource}_critical_percent']:
            raise ValueError('Warning threshold must not exceed critical threshold')
    if values['disk_critical_available_bytes'] > values['disk_min_available_bytes']:
        raise ValueError('Critical free-space floor must not exceed warning floor')
    return values


def incidents(snapshot, policy=None):
    """Return independently keyed storage incidents from a single observation."""
    thresholds = _policy(policy or {})
    result = []
    for filesystem in snapshot['filesystems']:
        for resource, prefix, field in (
                ('disk', 'disk', 'used_percent'), ('inodes', 'inode', 'inode_used_percent')):
            percent = filesystem[field]
            if percent is None:
                continue  # Some filesystems do not expose inode counters.
            if not isinstance(percent, (int, float)) or not math.isfinite(percent) or not 0 <= percent <= 100:
                raise ValueError('Invalid observed storage percentage')
            severity = None
            if percent >= thresholds[f'{prefix}_critical_percent']:
                severity = 'critical'
            elif percent >= thresholds[f'{prefix}_warning_percent']:
                severity = 'warning'
            if resource == 'disk':
                available = filesystem['available_bytes']
                if available < thresholds['disk_critical_available_bytes']:
                    severity = 'critical'
                elif available < thresholds['disk_min_available_bytes'] and severity is None:
                    severity = 'warning'
            if severity:
                result.append({
                    'key': f"{filesystem['path']}:{resource}",
                    'path': filesystem['path'], 'resource': resource,
                    'severity': severity, 'used_percent': percent,
                    'available_bytes': filesystem['available_bytes'],
                    'available_inodes': filesystem['available_inodes'],
                    'observed_at': snapshot['observed_at'],
                })
    return result


def reconcile(previous, current, now, cooldown_seconds=1800):
    """Reserve analysis once per transition, bounded across failures and threshold flaps.

    The returned state must be saved before analysis starts, and the caller must
    persist mark_analysis's outcome afterward. Recovery does not request a model.
    """
    if cooldown_seconds <= 0 or not math.isfinite(cooldown_seconds) or not math.isfinite(now):
        raise ValueError('A positive cooldown and finite current time are required')
    if previous is not None and (previous.get('version') != 1 or not isinstance(previous.get('active'), dict)):
        raise ValueError('Unsupported pressure state')
    old = (previous or {}).get('active', {})
    recent = copy.deepcopy((previous or {}).get('recent', {}))
    if not isinstance(recent, dict) or len(recent) > 32 or any(
            not isinstance(key, str) or isinstance(value, bool) or
            not isinstance(value, (int, float)) or not math.isfinite(value)
            for key, value in recent.items()):
        raise ValueError('Invalid recent pressure analysis history')
    # Upgrade existing version-one state without resetting its analysis cooldown.
    for key, entry in old.items():
        if entry.get('last_attempt_at') is not None:
            recent[key] = max(recent.get(key, entry['last_attempt_at']), entry['last_attempt_at'])
    state = {'version': 1, 'active': {}, 'recent': recent}
    events = []
    for incident in current:
        key = incident['key']
        if key in state['active'] or incident['severity'] not in ('warning', 'critical'):
            raise ValueError('Duplicate or invalid pressure incident')
        prior = old.get(key)
        entry = copy.deepcopy(prior or {})
        entry.update(incident)
        entry['first_seen_at'] = prior['first_seen_at'] if prior else now
        entry['last_seen_at'] = now
        transition = None
        if prior is None:
            transition = 'new'
        elif prior['severity'] == 'warning' and incident['severity'] == 'critical':
            transition = 'escalated'
        elif prior.get('analysis_status') in ('failed', 'pending', 'deferred') and now >= prior.get('retry_at', 0):
            transition = 'retry'
        if transition:
            retry_at = recent[key] + cooldown_seconds if key in recent else now
            eligible = now >= retry_at
            if eligible:
                recent[key] = now
                entry.update(analysis_status='pending', last_attempt_at=now,
                             retry_at=now + cooldown_seconds)
            else:
                entry.update(analysis_status='deferred', last_attempt_at=recent[key], retry_at=retry_at)
            events.append(dict(incident, transition=transition, analysis_eligible=eligible))
        state['active'][key] = entry
    for key, entry in old.items():
        if key not in state['active']:
            events.append(dict(entry, transition='recovered', analysis_eligible=False,
                               recovered_at=now))
    state['recent'] = dict(sorted(recent.items(), key=lambda item: (-item[1], item[0]))[:32])
    return state, events


def mark_analysis(state, keys, succeeded, now, cooldown_seconds=1800):
    """Record an analysis result on reserved incidents without changing observations."""
    if type(succeeded) is not bool or cooldown_seconds <= 0 or not math.isfinite(cooldown_seconds) or not math.isfinite(now):
        raise ValueError('Invalid analysis outcome')
    for key in keys:
        entry = state['active'][key]
        entry.update(analysis_status='succeeded' if succeeded else 'failed',
                     last_attempt_at=now, retry_at=None if succeeded else now + cooldown_seconds)
        state.setdefault('recent', {})[key] = now
    state['recent'] = dict(sorted(state['recent'].items(), key=lambda item: (-item[1], item[0]))[:32])


def load_state(path):
    """Read private regular state, failing closed on invalid or shared files."""
    path = Path(path)
    try:
        descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    except FileNotFoundError:
        return {'version': 1, 'active': {}}
    with os.fdopen(descriptor, encoding='utf-8') as source:
        metadata = os.fstat(source.fileno())
        if not stat.S_ISREG(metadata.st_mode) or metadata.st_uid != os.getuid() or metadata.st_mode & 0o077:
            raise ValueError('Pressure state must be an owned private regular file')
        state = json.load(source)
    if not isinstance(state, dict) or state.get('version') != 1 or not isinstance(state.get('active'), dict):
        raise ValueError('Unsupported pressure state')
    return state


def save_state(path, state):
    """Atomically replace private state; callers provide a dedicated private directory."""
    path = Path(path)
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    parent = path.parent.lstat()
    if not stat.S_ISDIR(parent.st_mode) or parent.st_uid != os.getuid() or parent.st_mode & 0o077:
        raise ValueError('Pressure state directory must be owned and private')
    descriptor, temporary = tempfile.mkstemp(prefix=f'.{path.name}.', dir=path.parent)
    try:
        with os.fdopen(descriptor, 'w', encoding='utf-8') as output:
            json.dump(state, output, allow_nan=False, sort_keys=True)
            output.write('\n')
            output.flush()
            os.fsync(output.fileno())
        os.replace(temporary, path)
        directory = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        try:
            os.fsync(directory)
        finally:
            os.close(directory)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)
