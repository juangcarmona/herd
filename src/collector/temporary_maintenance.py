#!/usr/bin/env python3
"""Fixed, operator-authorized cleanup of expired generated package caches.

Agent requests select neither paths nor commands. The gateway supplies a private
policy and an authenticated execution ID. Plans expire and bind exact metadata;
cleanup uses directory descriptors and never follows links or crosses devices.
"""
import argparse
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import tempfile
import time


class MaintenanceError(Exception):
    pass


def private_read(path, maximum=64 * 1024 * 1024):
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd) as source:
        info = os.fstat(source.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid() or info.st_mode & 0o077:
            raise MaintenanceError('Private operator-owned file required.')
        raw = source.read(maximum + 1)
        if len(raw) > maximum:
            raise MaintenanceError('Private document exceeds limit.')
        return json.loads(raw)


def private_write(path, value):
    path = Path(path)
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    info = path.parent.lstat()
    if not stat.S_ISDIR(info.st_mode) or info.st_uid != os.getuid() or info.st_mode & 0o077:
        raise MaintenanceError('Private state directory required.')
    fd, temporary = tempfile.mkstemp(prefix='.maintenance-', dir=path.parent)
    try:
        with os.fdopen(fd, 'w') as stream:
            json.dump(value, stream, separators=(',', ':'))
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def load_policy(path):
    policy = private_read(path, 32768)
    if set(policy) != {'version', 'enabled', 'stateDirectory', 'referenceImage', 'roots', 'pressure', 'limits'} or policy['version'] != 1:
        raise MaintenanceError('Invalid policy fields.')
    if type(policy['enabled']) is not bool:
        raise MaintenanceError('Invalid policy activation.')
    if not isinstance(policy['referenceImage'], str) or not re.fullmatch('sha256:[a-f0-9]{64}', policy['referenceImage']):
        raise MaintenanceError('Immutable operator-approved reference observer image required.')
    state = Path(policy['stateDirectory'])
    if not state.is_absolute() or state.is_symlink() or str(state.resolve()) != str(state):
        raise MaintenanceError('Canonical absolute state directory required.')
    roots = policy['roots']
    if not isinstance(roots, list) or not 1 <= len(roots) <= 16:
        raise MaintenanceError('Bounded exact cache roots required.')
    paths = []
    for root in roots:
        if set(root) != {'path', 'retentionSeconds'}:
            raise MaintenanceError('Invalid cache rule.')
        p = Path(root['path'])
        # A cache can be regenerated; source, credentials and whole test roots
        # cannot. Exact paths are still independently operator approved.
        if not p.is_absolute() or len(p.parts) < 4 or p.parts[1] != 'tmp' or '..' in p.parts:
            raise MaintenanceError('Only exact temporary generated caches are supported.')
        if not (p.name == 'node_modules' or p.parts[-2:] == ('.nuget', 'packages')):
            raise MaintenanceError('Only generated dependency caches are supported.')
        if type(root['retentionSeconds']) is not int or not 86400 <= root['retentionSeconds'] <= 31536000:
            raise MaintenanceError('Cache retention must be at least one day.')
        paths.append(str(p))
    if len(set(paths)) != len(paths) or any(a != b and Path(a) in Path(b).parents for a in paths for b in paths):
        raise MaintenanceError('Duplicate or overlapping cache roots.')
    pressure = policy['pressure']
    if set(pressure) != {'path', 'resource', 'usedPercent'} or pressure['path'] not in ('/', '/tmp') or pressure['resource'] not in ('disk', 'inodes'):
        raise MaintenanceError('Invalid pressure condition.')
    if type(pressure['usedPercent']) not in (int, float) or not 50 <= pressure['usedPercent'] <= 99:
        raise MaintenanceError('Invalid pressure threshold.')
    limits = policy['limits']
    if set(limits) != {'maxEntries', 'maxBytes', 'maxSeconds', 'maxRoots'}:
        raise MaintenanceError('Explicit execution limits required.')
    for key, lower, upper in [('maxEntries', 1, 250000), ('maxBytes', 1, 17179869184), ('maxSeconds', 1, 90), ('maxRoots', 1, 16)]:
        if type(limits[key]) is not int or not lower <= limits[key] <= upper:
            raise MaintenanceError('Invalid execution limit.')
    if any(os.stat('/tmp').st_dev != os.stat(p).st_dev for p in paths if os.path.exists(p)):
        raise MaintenanceError('Cache must remain on the temporary filesystem.')
    return policy


def fingerprint(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def capacity(path):
    value = os.statvfs(path)
    used = value.f_blocks - value.f_bfree
    available = value.f_bavail
    return {'path': path, 'availableBytes': available * value.f_frsize,
            'availableInodes': value.f_favail, 'totalInodes': value.f_files,
            'diskUsedPercent': 100 * used / max(1, used + available),
            'inodeUsedPercent': 100 * (value.f_files - value.f_favail) / max(1, value.f_files)}


def under_pressure(policy):
    data = capacity(policy['pressure']['path'])
    key = 'inodeUsedPercent' if policy['pressure']['resource'] == 'inodes' else 'diskUsedPercent'
    return data[key] >= policy['pressure']['usedPercent']


def signature(info):
    return [info.st_dev, info.st_ino, info.st_mode, info.st_uid, info.st_size,
            info.st_mtime_ns, info.st_ctime_ns, info.st_nlink, info.st_blocks * 512]


def open_directory(path):
    """Reject symlinked ancestors, including a replaced cache's parents."""
    fd = os.open('/', os.O_RDONLY | os.O_DIRECTORY)
    try:
        for component in Path(path).parts[1:]:
            next_fd = os.open(component, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=fd)
            os.close(fd)
            fd = next_fd
        return fd
    except BaseException:
        os.close(fd)
        raise


def tree(path, retention, deadline, maximum):
    rows = []
    cutoff = time.time() - retention
    # NuGet creates group-writable descendants even in a private test home.
    # Accept that only behind the exact operator-owned 0700 temporary boundary.
    boundary = Path(*Path(path).parts[:3])
    boundary_info = boundary.lstat()
    if not stat.S_ISDIR(boundary_info.st_mode) or boundary_info.st_uid != os.getuid() or boundary_info.st_mode & 0o077:
        raise MaintenanceError('Cache requires a private temporary ancestor.')
    fd = open_directory(path)
    device = os.fstat(fd).st_dev
    def visit(directory, prefix, depth):
        if depth > 64 or time.monotonic() > deadline:
            raise MaintenanceError('Cache traversal deadline/depth exceeded.')
        with os.scandir(directory) as entries:
            names = sorted(entry.name for entry in entries)
        for name in names:
            if len(rows) >= maximum or time.monotonic() > deadline:
                raise MaintenanceError('Cache traversal budget exceeded.')
            if name == '.git':
                raise MaintenanceError('Repository metadata in cache; preserve it.')
            info = os.stat(name, dir_fd=directory, follow_symlinks=False)
            if info.st_uid != os.getuid() or info.st_dev != device or (not stat.S_ISLNK(info.st_mode) and info.st_mode & 0o002):
                raise MaintenanceError('Cache ownership/device/write permissions changed.')
            if max(info.st_mtime, info.st_ctime) > cutoff:
                raise MaintenanceError('Cache contains recently changed entries.')
            if not (stat.S_ISDIR(info.st_mode) or stat.S_ISREG(info.st_mode) or stat.S_ISLNK(info.st_mode)):
                raise MaintenanceError('Special file in cache; preserve it.')
            if stat.S_ISLNK(info.st_mode):
                raise MaintenanceError('Linked cache entry is outside the initial cleanup policy.')
            if stat.S_ISREG(info.st_mode) and info.st_nlink != 1:
                raise MaintenanceError('Hard-linked file in cache; preserve it.')
            relative = prefix + [name]
            if stat.S_ISDIR(info.st_mode):
                child = os.open(name, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=directory)
                try:
                    if signature(os.fstat(child)) != signature(info):
                        raise MaintenanceError('Directory changed during traversal.')
                    visit(child, relative, depth + 1)
                finally:
                    os.close(child)
            rows.append([relative, signature(info)])
    try:
        root = os.fstat(fd)
        if root.st_uid != os.getuid() or root.st_mode & 0o002 or max(root.st_mtime, root.st_ctime) > cutoff:
            raise MaintenanceError('Cache root is not expired and operator-owned.')
        visit(fd, [], 0)
        rows.append([[], signature(root)])
        return rows
    finally:
        os.close(fd)


def known_references(policy, paths):
    """Inspect host process references and every Docker bind, without host writes.

    The fixed observer needs host procfs read visibility, including protected
    systemd processes. Its ephemeral container alone receives SYS_PTRACE and
    DAC_OVERRIDE with an unconfined AppArmor profile; agents receive neither.
    There are no host data mounts or network, the root filesystem is read-only,
    and only fixed source reads procfs. Inputs contain policy-selected anchors,
    never agent commands. An incomplete observation blocks cleanup.
    """
    anchors = [str(Path(*Path(p).parts[:3])) for p in paths]
    source = Path(__file__).with_name('maintenance_process_refs.py').read_text()
    if len(source.encode()) > 32768:
        raise MaintenanceError('Fixed process observer source exceeds limit.')
    name = f'herd-maintenance-refs-{os.getpid()}-{time.time_ns()}'
    command = [
        '/usr/bin/docker', 'run', '--rm', '--pull=never', '-i', '--name', name,
        '--pid=host', '--network=none', '--read-only', '--cap-drop=ALL',
        '--cap-add=SYS_PTRACE', '--cap-add=DAC_OVERRIDE',
        '--security-opt=no-new-privileges', '--security-opt=apparmor=unconfined',
        '--user', '0', '--memory=128m', '--cpus=0.5', '--pids-limit=16',
        '--ulimit=nofile=256:256', '--entrypoint', '/usr/bin/python3',
        policy['referenceImage'], '-c', source,
    ]
    try:
        observed = subprocess.run(command, input=json.dumps({'anchors': anchors, 'ignorePids': []}),
                                  check=True, capture_output=True, text=True, timeout=15)
        if len(observed.stdout.encode()) > 8192 or len(observed.stderr.encode()) > 8192:
            raise MaintenanceError('Process reference observer output exceeds limit.')
        result = json.loads(observed.stdout)
        if (not isinstance(result, dict) or set(result) != {'inUse', 'complete', 'unreadableCount'}
                or type(result['inUse']) is not bool or type(result['complete']) is not bool
                or type(result['unreadableCount']) is not int or result['unreadableCount'] < 0
                or not result['complete'] or result['unreadableCount']):
            raise MaintenanceError('Host process references cannot be completely inspected.')
        if result['inUse']:
            return True
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        if isinstance(error, subprocess.TimeoutExpired):
            # Terminating the Docker client alone need not stop its container.
            try:
                subprocess.run(['/usr/bin/docker', 'rm', '-f', name], capture_output=True, timeout=5)
            except (OSError, subprocess.SubprocessError):
                pass
        raise MaintenanceError('Host process reference observer unavailable.') from error
    try:
        ids = subprocess.run(['/usr/bin/docker', 'ps', '-aq'], check=True, capture_output=True, text=True, timeout=5).stdout.split()
        if len(ids) > 1024:
            raise MaintenanceError('Container reference limit exceeded.')
        if ids:
            data = subprocess.run(['/usr/bin/docker', 'inspect', '--format', '{{json .Mounts}}', *ids],
                                  check=True, capture_output=True, text=True, timeout=10).stdout
            for record in data.splitlines():
                for mount in json.loads(record):
                    if mount.get('Type') == 'bind':
                        source = Path(mount['Source'])
                        if any(source == Path(p) or source in Path(p).parents or Path(p) in source.parents for p in paths):
                            return True
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        raise MaintenanceError('Container references cannot be inspected.') from error
    return False


def build_plan(policy, execution):
    result = {'status': 'not-needed', 'executionId': execution, 'eligibleRoots': 0,
              'estimatedEntries': 0, 'estimatedBytes': 0}
    if not policy['enabled'] or not under_pressure(policy):
        return result
    limit = policy['limits']; candidates = []; deadline = time.monotonic() + limit['maxSeconds']
    for rule in policy['roots']:
        if not Path(rule['path']).exists():
            continue
        try:
            rows = tree(rule['path'], rule['retentionSeconds'], deadline, limit['maxEntries'])
        except (MaintenanceError, OSError):
            continue
        count = len(rows); size = sum(row[1][8] for row in rows)
        if count <= 1:
            continue
        if len(candidates) >= limit['maxRoots'] or count + result['estimatedEntries'] > limit['maxEntries'] or size + result['estimatedBytes'] > limit['maxBytes']:
            continue
        candidates.append({'rule': rule, 'entries': rows})
        result['estimatedEntries'] += count; result['estimatedBytes'] += size
    if not candidates:
        return result | {'status': 'no-candidates'}
    if known_references(policy, [candidate['rule']['path'] for candidate in candidates]):
        return result | {'status': 'blocked', 'reason': 'active-reference'}
    plan = {'executionId': execution, 'policyHash': fingerprint(policy), 'createdAt': time.time(),
            'expiresAt': time.time() + 120, 'candidates': candidates}
    plan_id = fingerprint(plan)
    plan['planId'] = plan_id
    private_write(Path(policy['stateDirectory']) / (execution + '.plan.json'), plan)
    return result | {'status': 'planned', 'planId': plan_id, 'eligibleRoots': len(candidates)}


def remove_tree(path, expected, deadline, counts):
    """Revalidate the complete tree, then unlink relative to held descriptors."""
    root = open_directory(path)
    try:
        for parts, expected_signature in expected:
            if time.monotonic() > deadline:
                raise MaintenanceError('Cleanup deadline reached.')
            parent = os.dup(root)
            try:
                for component in parts[:-1]:
                    child = os.open(component, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=parent)
                    os.close(parent); parent = child
                if not parts:
                    continue
                name = parts[-1]
                actual = os.stat(name, dir_fd=parent, follow_symlinks=False)
                if stat.S_ISDIR(expected_signature[2]):
                    if signature(actual)[:4] != expected_signature[:4]:
                        raise MaintenanceError('Directory identity changed during cleanup.')
                    os.rmdir(name, dir_fd=parent)
                else:
                    if signature(actual) != expected_signature:
                        raise MaintenanceError('File changed during cleanup.')
                    os.unlink(name, dir_fd=parent)
                counts['removedEntries'] += 1
                counts['removedBytes'] += expected_signature[8]
            finally:
                os.close(parent)
    finally:
        os.close(root)
    # Keep the empty cache root: its parent, credentials and fixture are outside
    # the deletion operation. Package managers can recreate their entries later.


def apply_plan(policy, execution):
    folder = Path(policy['stateDirectory'])
    receipt = folder / (execution + '.receipt.json')
    if receipt.exists():
        return private_read(receipt)
    plan = private_read(folder / (execution + '.plan.json'))
    original_hash = plan.pop('planId')
    if plan['executionId'] != execution or plan['policyHash'] != fingerprint(policy) or fingerprint(plan) != original_hash or time.time() > plan['expiresAt']:
        raise MaintenanceError('Expired or changed plan/policy.')
    result = {'status': 'blocked', 'executionId': execution, 'planId': original_hash,
              'removedEntries': 0, 'removedBytes': 0,
              'before': {'filesystems': [capacity('/'), capacity('/tmp')]}}
    if not policy['enabled'] or not under_pressure(policy):
        return result | {'status': 'not-needed', 'reason': 'pressure-cleared'}
    paths = [c['rule']['path'] for c in plan['candidates']]
    if known_references(policy, paths):
        return result | {'reason': 'active-reference'}
    deadline = time.monotonic() + policy['limits']['maxSeconds']
    for candidate in plan['candidates']:
        rule = candidate['rule']
        if rule not in policy['roots'] or tree(rule['path'], rule['retentionSeconds'], deadline, policy['limits']['maxEntries']) != candidate['entries']:
            raise MaintenanceError('Candidate changed since plan.')
    # Reservation precedes the first deletion. A crash or killed gateway cannot
    # retry an uncertain operation; the persisted partial receipt is authoritative.
    result['status'] = 'partial'; result['reason'] = 'reserved-operation'
    private_write(receipt, result)
    try:
        for candidate in plan['candidates']:
            if not under_pressure(policy):
                break
            remove_tree(candidate['rule']['path'], candidate['entries'], deadline, result)
        result.update(status='completed', reason='bounded-plan-applied')
    except (OSError, MaintenanceError):
        result['reason'] = 'changed-candidate-or-execution-limit'
    result['after'] = {'filesystems': [capacity('/'), capacity('/tmp')]}
    result['pressureRemains'] = under_pressure(policy)
    private_write(receipt, result)
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--policy', required=True)
    parser.add_argument('--operation', choices=('plan', 'cleanup'), required=True)
    parser.add_argument('--execution', required=True)
    args = parser.parse_args()
    if not re.fullmatch('[a-f0-9]{32}', args.execution):
        raise MaintenanceError('Gateway execution identifier required.')
    policy = load_policy(args.policy)
    folder = Path(policy['stateDirectory']); folder.mkdir(parents=True, mode=0o700, exist_ok=True)
    info = folder.lstat()
    if not stat.S_ISDIR(info.st_mode) or info.st_uid != os.getuid() or info.st_mode & 0o077:
        raise MaintenanceError('Private operator state required.')
    lock = os.open(folder / 'operation.lock', os.O_WRONLY | os.O_CREAT | os.O_NOFOLLOW, 0o600)
    with os.fdopen(lock, 'w') as stream:
        fcntl.flock(stream, fcntl.LOCK_EX | fcntl.LOCK_NB)
        value = build_plan(policy, args.execution) if args.operation == 'plan' else apply_plan(policy, args.execution)
    print(json.dumps(value, separators=(',', ':')))


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, KeyError, TypeError, MaintenanceError):
        raise SystemExit('Maintenance refused; inspect private policy, references and receipts.')
