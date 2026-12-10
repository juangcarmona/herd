#!/usr/bin/env python3
"""Container entrypoint: fail closed on missing Landlock, deny outbound TCP/UDP."""
import ctypes as c
import os
import resource
import re
import sys
from isolate_agent import Filter, Program, Rule

ROLES = {'suricata': 62001, 'hawk': 62002, 'spider': 62003, 'shepherd': 62004}
def isolate(role):
    uid = os.getuid()
    if (not re.fullmatch(r'[a-z][a-z0-9-]{0,31}', role) or
            (role in ROLES and uid != ROLES[role]) or
            (role not in ROLES and not 62100 <= uid <= 62115)):
        raise SystemExit('Dedicated agent UID required')
    state = '/state/' + role if role in ROLES else '/state/slots/' + str(uid)
    os.chdir(state)
    libc = c.CDLL(None, use_errno=True)
    if libc.syscall(444, 0, 0, 1) < 4:
        raise SystemExit('Landlock ABI >= 4 required')
    class Attr(c.Structure):
        _fields_ = [('fs', c.c_uint64), ('net', c.c_uint64)]
    handled = (1 << 15) - 1
    attr = Attr(handled, 2)  # Handle CONNECT_TCP without any allow rule; listeners remain usable.
    fd = libc.syscall(444, c.byref(attr), c.sizeof(attr), 0)
    if fd < 0:
        raise OSError(c.get_errno(), 'landlock_create_ruleset')
    read = ['/app', '/usr', '/lib', '/lib64', '/etc/ld.so.cache', '/etc/ssl', '/etc/passwd',
            '/proc/self', '/proc/meminfo', '/proc/stat', '/proc/cpuinfo', '/proc/mounts',
            '/sys/devices/system/cpu', '/sys/fs/cgroup', '/dev/null', '/dev/urandom', '/run/herd']
    for path, rights in [(p, 13) for p in read] + [(state, handled)]:
        if not os.path.exists(path):
            continue
        parent = os.open(path, os.O_PATH | os.O_CLOEXEC)
        if not os.path.isdir(path):
            rights &= 7 | (1 << 14)
        rule = Rule(rights, parent)
        if libc.syscall(445, fd, 1, c.byref(rule), 0):
            raise OSError(c.get_errno(), 'landlock_add_rule')
        os.close(parent)
    if libc.prctl(38, 1, 0, 0, 0) or libc.syscall(446, fd, 0):
        raise OSError(c.get_errno(), 'landlock_restrict_self')
    os.close(fd)
    # Allow socket(AF_UNIX, *), socket(AF_INET/INET6, SOCK_STREAM), no other families/types.
    ins = [(0x20,0,0,4),(0x15,1,0,0xc000003e),(0x06,0,0,0x80000000),
           (0x20,0,0,0),(0x35,0,1,0x40000000),(0x06,0,0,0x80000000)]
    for nr in [101,310,311,425,426,427,304,303,438]:
        ins += [(0x15,0,1,nr),(0x06,0,0,0x50001)]
    # Branch over socket validation for all other syscalls.
    ins += [(0x15,0,10,41), (0x20,0,0,16), (0x15,7,0,1), (0x15,1,0,2),
            (0x15,0,4,10), (0x20,0,0,24), (0x54,0,0,15), (0x15,2,0,1),
            (0x06,0,0,0x50001), (0x06,0,0,0x50001), (0x06,0,0,0x7fff0000),
            (0x06,0,0,0x7fff0000)]
    filters = (Filter * len(ins))(*(Filter(*i) for i in ins))
    prog = Program(len(ins), filters)
    if libc.prctl(22,2,c.byref(prog),0,0):
        raise OSError(c.get_errno(), 'seccomp')
    resource.setrlimit(resource.RLIMIT_CORE, (0,0))
    resource.setrlimit(resource.RLIMIT_NOFILE, (256,256))
    env = {'PATH':'/usr/bin:/bin', 'LANG':'C.UTF-8', 'HOME':state, 'TMPDIR':state,
           'DOTNET_EnableDiagnostics':'0', 'DOTNET_CLI_TELEMETRY_OPTOUT':'1',
           'DOTNET_PROCESSOR_COUNT':'2', 'HERD_SOCKET':'/run/herd/gateway.sock', 'HERD_AGENT_STATE':state}
    return env


if __name__ == "__main__":
    role = sys.argv[1] if len(sys.argv) == 2 else ""
    env = isolate(role)
    os.execve('/usr/bin/dotnet', ['dotnet','/app/Herd.AgentHost.dll','--agent',role,'--serve'], env)
