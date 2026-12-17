#!/usr/bin/env python3
"""Fail-closed Linux x86_64 node client sandbox (Landlock ABI 6 + seccomp)."""
import argparse
import ctypes as c
import json
import os
import platform
import resource
import sys
from pathlib import Path

from isolate_agent import Filter, Program, Rule


class Ruleset(c.Structure):
    _fields_ = [('filesystem', c.c_uint64), ('network', c.c_uint64), ('scoped', c.c_uint64)]


class Port(c.Structure):
    _fields_ = [('access', c.c_uint64), ('port', c.c_uint64)]


def enforce(read, executable, state, port):
    if sys.platform != 'linux' or platform.machine() != 'x86_64':
        raise RuntimeError('Linux x86_64 required')
    libc = c.CDLL(None, use_errno=True)
    if libc.syscall(444, 0, 0, 1) < 6:
        raise RuntimeError('Landlock ABI 6 required')
    # All filesystem actions handled; no device ioctl, TCP bind or cross-sandbox signals.
    attr = Ruleset((1 << 16) - 1, 3, 3)
    fd = libc.syscall(444, c.byref(attr), c.sizeof(attr), 0)
    if fd < 0:
        raise OSError(c.get_errno(), 'landlock_create_ruleset')
    try:
        grants = [(p, (1 | 4 | 8) if p in ['/usr/lib', '/lib', '/lib64'] else (4 | 8)) for p in read]
        grants += [(executable, 1 | 4), (state, 2 | 4 | 8 | 32 | 256 | 8192 | 16384)]
        for path, rights in grants:
            if not os.path.exists(path):
                continue
            parent = os.open(path, os.O_PATH | os.O_CLOEXEC)
            try:
                if not os.path.isdir(path):
                    rights &= 1 | 2 | 4 | 16384
                rule = Rule(rights, parent)
                if libc.syscall(445, fd, 1, c.byref(rule), 0):
                    raise OSError(c.get_errno(), 'landlock_add_rule')
            finally:
                os.close(parent)
        rule = Port(2, port)  # Only outbound TCP to the configured port; TLS binds server identity.
        if libc.syscall(445, fd, 2, c.byref(rule), 0):
            raise OSError(c.get_errno(), 'landlock_add_network_rule')
        if libc.prctl(38, 1, 0, 0, 0) or libc.syscall(446, fd, 0):
            raise OSError(c.get_errno(), 'landlock_restrict_self')
    finally:
        os.close(fd)
    instructions = [(0x20, 0, 0, 4), (0x15, 1, 0, 0xc000003e), (0x06, 0, 0, 0x80000000),
                    (0x20, 0, 0, 0), (0x35, 0, 1, 0x40000000), (0x06, 0, 0, 0x80000000)]
    for number in [43, 49, 50, 53, 101, 288, 303, 304, 310, 311, 425, 426, 427, 438]:
        instructions += [(0x15, 0, 1, number), (0x06, 0, 0, 0x50001)]
    # socket() must be AF_INET/SOCK_STREAM, protocol 0 or TCP; no Unix/Docker, UDP or IPv6.
    instructions += [(0x15, 0, 11, 41), (0x20, 0, 0, 16), (0x15, 1, 0, 2),
                     (0x06, 0, 0, 0x50001), (0x20, 0, 0, 24), (0x54, 0, 0, 15),
                     (0x15, 1, 0, 1), (0x06, 0, 0, 0x50001), (0x20, 0, 0, 32),
                     (0x15, 2, 0, 0), (0x15, 1, 0, 6), (0x06, 0, 0, 0x50001),
                     (0x06, 0, 0, 0x7fff0000)]
    filters = (Filter * len(instructions))(*(Filter(*i) for i in instructions))
    program = Program(len(instructions), filters)
    if libc.prctl(22, 2, c.byref(program), 0, 0):
        raise OSError(c.get_errno(), 'seccomp')


def validate_state_separation(state, protected):
    """Landlock grants accumulate: writable replay must never contain a protected input."""
    state = Path(state)
    if not state.is_absolute() or not state.is_dir() or state in [Path('/'), Path('/tmp'), Path.home()]:
        raise ValueError('Dedicated existing absolute state directory required')
    resolved = state.resolve(strict=True)
    for value in protected:
        path = Path(value).resolve()
        if path == resolved or resolved in path.parents:
            raise ValueError('Replay directory overlaps a protected input')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config', required=True)
    parser.add_argument('--executable', required=True)
    parser.add_argument('--continuous', action='store_true')
    args = parser.parse_args()
    if os.geteuid() == 0:
        parser.error('Non-root observer required')
    config_path, executable = Path(args.config), Path(args.executable)
    if not config_path.is_absolute() or not executable.is_absolute():
        parser.error('Absolute paths required')
    # The Rust client remains authoritative for protected paths/schema; this launcher only restricts.
    config = json.loads(config_path.read_bytes())
    from urllib.parse import urlsplit
    from ipaddress import IPv4Address
    endpoint = urlsplit(config['endpoint'])
    IPv4Address(endpoint.hostname)  # No DNS or IPv6 sandbox exceptions.
    if endpoint.scheme != 'https' or not endpoint.port:
        parser.error('Explicit IPv4 HTTPS authority required')
    state = Path(config['replayFile']).parent
    validate_state_separation(state, [str(config_path), str(executable)] + [config[k] for k in
        ['certificateFile', 'privateKeyFile', 'trustCertificateFile', 'policyFile', 'projectionFile']])
    read = ['/usr/lib', '/lib', '/lib64', '/etc/ld.so.cache', '/dev/urandom', '/dev/null',
            '/proc/loadavg', '/proc/meminfo', '/proc/stat', str(config_path)]
    read += [config[k] for k in ['certificateFile', 'privateKeyFile', 'trustCertificateFile']]
    # Dedicated directories retain read access across atomic policy/projection replacement.
    read += [str(Path(config[k]).parent) for k in ['policyFile', 'projectionFile']]
    os.chdir(state)
    for fd in [int(p) for p in os.listdir('/proc/self/fd')]:
        if fd > 2:
            try:
                os.close(fd)
            except OSError:
                pass
    environment = {'PATH': '/usr/bin:/bin', 'LANG': 'C.UTF-8', 'HOME': str(state), 'TMPDIR': str(state)}
    os.environ.clear()
    os.environ.update(environment)
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    resource.setrlimit(resource.RLIMIT_NOFILE, (64, 64))
    enforce(read, str(executable), str(state), endpoint.port)
    os.execve(executable, [str(executable), '--connect' if args.continuous else '--connect-once', '--config', str(config_path)], environment)


if __name__ == '__main__':
    main()
