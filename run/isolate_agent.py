#!/usr/bin/env python3
"""Linux x86_64 fail-closed Landlock + seccomp launcher; no root or user namespace."""
import argparse
import ctypes as c
import os
import platform
import resource
import socket
import sys


class Rule(c.Structure):
    _layout_ = 'ms'
    _pack_ = 1
    _fields_ = [('access', c.c_uint64), ('parent', c.c_int32)]


class Filter(c.Structure):
    _fields_ = [('code', c.c_ushort), ('jt', c.c_ubyte), ('jf', c.c_ubyte), ('k', c.c_uint32)]


class Program(c.Structure):
    _fields_ = [('length', c.c_ushort), ('filters', c.POINTER(Filter))]


def enforce(read, state):
    if platform.machine() != 'x86_64' or sys.platform != 'linux':
        raise RuntimeError('Only Linux x86_64 has been verified')
    libc = c.CDLL(None, use_errno=True)
    abi = libc.syscall(444, 0, 0, 1)
    if abi < 3:
        raise RuntimeError('Landlock ABI >= 3 required')
    handled = (1 << 15) - 1  # Includes REFER and TRUNCATE; devices are denied by filesystem policy.
    attr = c.c_uint64(handled)
    fd = libc.syscall(444, c.byref(attr), c.sizeof(attr), 0)
    if fd < 0:
        raise OSError(c.get_errno(), 'landlock_create_ruleset')
    try:
        for path, rights in [(p, 1 | 4 | 8) for p in read] + [(state, handled)]:
            if not os.path.exists(path):
                continue
            parent = os.open(path, os.O_PATH | os.O_CLOEXEC)
            try:
                if not os.path.isdir(path):
                    rights &= 1 | 2 | 4 | (1 << 14)
                rule = Rule(rights, parent)
                if libc.syscall(445, fd, 1, c.byref(rule), 0):
                    raise OSError(c.get_errno(), 'landlock_add_rule')
            finally:
                os.close(parent)
        if libc.prctl(38, 1, 0, 0, 0) or libc.syscall(446, fd, 0):
            raise OSError(c.get_errno(), 'landlock_restrict_self')
    finally:
        os.close(fd)
    # Check architecture and block x32/compat escapes; deny all socket families except AF_UNIX.
    # Also deny ptrace, process_vm_*, io_uring and handle-based filesystem bypasses.
    instructions = [(0x20, 0, 0, 4), (0x15, 1, 0, 0xc000003e), (0x06, 0, 0, 0x80000000),
                    (0x20, 0, 0, 0), (0x35, 0, 1, 0x40000000), (0x06, 0, 0, 0x80000000)]
    for number in [41, 42, 101, 310, 311, 425, 426, 427, 304, 303, 438]:
        instructions += [(0x15, 0, 1, number), (0x06, 0, 0, 0x50001)]
    instructions += [(0x15, 0, 3, 41), (0x20, 0, 0, 16), (0x15, 1, 0, 1),
                     (0x06, 0, 0, 0x50001), (0x06, 0, 0, 0x7fff0000)]
    filters = (Filter * len(instructions))(*(Filter(*i) for i in instructions))
    prog = Program(len(instructions), filters)
    if libc.prctl(22, 2, c.byref(prog), 0, 0):
        raise OSError(c.get_errno(), 'seccomp')


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--read', action='append', default=[])
    p.add_argument('--state', required=True)
    p.add_argument('command', nargs=argparse.REMAINDER)
    a = p.parse_args()
    command = a.command[1:] if a.command[:1] == ['--'] else a.command
    if not command or not os.path.isabs(command[0]):
        p.error('Absolute executable required')
    state = os.path.realpath(a.state)
    if not os.path.isdir(state) or state in ['/', '/tmp', '/var', '/home']:
        p.error('Dedicated existing state directory required')
    os.chdir(state)
    # No inherited extra descriptors or operator environment, especially LD_PRELOAD or API keys.
    gateway = None
    if 'HERD_SOCKET' in os.environ:
        gateway = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        gateway.connect(os.environ['HERD_SOCKET'])
        os.set_inheritable(gateway.fileno(), True)
    for fd in (int(value) for value in os.listdir('/proc/self/fd')):
        if fd > 2 and (gateway is None or fd != gateway.fileno()):
            try:
                os.close(fd)
            except OSError:
                pass
    safe_env = {'PATH': '/usr/bin:/bin', 'LANG': 'C.UTF-8', 'HOME': state, 'TMPDIR': state,
                'DOTNET_EnableDiagnostics': '0', 'DOTNET_CLI_TELEMETRY_OPTOUT': '1',
                'DOTNET_PROCESSOR_COUNT': '2', 'HERD_AGENT_STATE': state}
    if gateway is not None:
        safe_env['HERD_SOCKET'] = os.environ['HERD_SOCKET']
        safe_env['HERD_SOCKET_FD'] = str(gateway.fileno())
    os.environ.clear()
    os.environ.update(safe_env)
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    resource.setrlimit(resource.RLIMIT_NOFILE, (256, 256))
    read = ['/usr', '/lib', '/lib64', '/etc/ld.so.cache', '/etc/ssl', '/proc/self',
            '/proc/meminfo', '/proc/stat', '/proc/cpuinfo', '/proc/mounts',
            '/sys/devices/system/cpu', '/sys/fs/cgroup', '/dev/null', '/dev/urandom'] + a.read
    enforce(read, state)
    os.execve(command[0], command, safe_env)


if __name__ == '__main__':
    main()
