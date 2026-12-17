#!/usr/bin/env python3
"""Read-only process reference inspection for the fixed maintenance observer.

Run only in the operator-selected, pinned observer container. The caller grants
read visibility of host procfs; this program never ptraces a process, reads its
memory, or emits command lines, environment values, descriptor names or paths.
"""
import json
import os
import signal
from pathlib import Path
import sys
import time


MAX_INPUT_BYTES = 32768
MAX_PROCESSES = 16384
MAX_DESCRIPTORS = 200000
MAX_DOCUMENT_BYTES = 16 * 1024 * 1024
MAX_SECONDS = 10


class InspectionUnavailable(Exception):
    pass


def validate_request(value):
    if not isinstance(value, dict) or set(value) != {'anchors', 'ignorePids'}:
        raise ValueError('Invalid reference request.')
    anchors = value['anchors']
    if not isinstance(anchors, list) or not 1 <= len(anchors) <= 16:
        raise ValueError('Bounded exact temporary anchors required.')
    for anchor in anchors:
        if not isinstance(anchor, str) or not 1 <= len(anchor) <= 4096 or '\0' in anchor:
            raise ValueError('Invalid temporary anchor.')
        path = Path(anchor)
        if (not path.is_absolute() or len(path.parts) < 3 or path.parts[1] != 'tmp'
                or '..' in path.parts or str(path) != anchor):
            raise ValueError('Canonical exact temporary anchor required.')
    ignored = value['ignorePids']
    if (not isinstance(ignored, list) or len(ignored) > 16
            or any(type(pid) is not int or pid <= 0 for pid in ignored)):
        raise ValueError('Invalid ignored process identifiers.')
    return [anchor.encode() for anchor in anchors], set(ignored) | {os.getpid()}


def bounded_read(path, deadline):
    result = bytearray()
    with open(path, 'rb', buffering=0) as source:
        while True:
            if time.monotonic() > deadline:
                raise InspectionUnavailable('Inspection deadline exceeded.')
            chunk = source.read(min(65536, MAX_DOCUMENT_BYTES + 1 - len(result)))
            if not chunk:
                return bytes(result)
            result.extend(chunk)
            if len(result) > MAX_DOCUMENT_BYTES:
                raise InspectionUnavailable('Process document limit exceeded.')


def process_state(process, deadline):
    # A comm value may contain spaces and parentheses. Fields after its final
    # closing parenthesis begin with state; flags is field 9 of proc_pid_stat.
    record = bounded_read(process / 'stat', deadline)
    end = record.rfind(b')')
    if end < 0:
        raise InspectionUnavailable('Invalid process state.')
    fields = record[end + 1:].split()
    if len(fields) < 7:
        raise InspectionUnavailable('Incomplete process state.')
    return fields[0], bool(int(fields[6]) & 0x00200000)


def inspect(request, proc_root=Path('/proc')):
    """Return only conservative use/completeness counters, without host data."""
    anchors, ignored = validate_request(request)
    deadline = time.monotonic() + MAX_SECONDS
    unreadable = 0
    descriptors = 0

    def matches(value):
        return any(anchor in value for anchor in anchors)

    try:
        with os.scandir(proc_root) as entries:
            processes = [Path(entry.path) for entry in entries if entry.name.isdecimal()]
        if len(processes) > MAX_PROCESSES:
            raise InspectionUnavailable('Process count limit exceeded.')
        for process in processes:
            if int(process.name) in ignored:
                continue
            if time.monotonic() > deadline:
                raise InspectionUnavailable('Inspection deadline exceeded.')
            try:
                state, kernel_thread = process_state(process, deadline)
                if state in (b'Z', b'X', b'x'):
                    continue
                for name in ('cwd', 'root', 'exe'):
                    try:
                        if matches(os.fsencode(os.readlink(process / name))):
                            return {'inUse': True, 'complete': unreadable == 0, 'unreadableCount': unreadable}
                    except FileNotFoundError:
                        # Kernel threads have no userspace executable. For a
                        # userspace process, confirm exit rather than ignoring
                        # an unavailable live reference.
                        if not kernel_thread:
                            after, _ = process_state(process, deadline)
                            if after not in (b'Z', b'X', b'x'):
                                raise InspectionUnavailable('Live process reference unavailable.')
                for name in ('cmdline', 'environ', 'maps'):
                    try:
                        if matches(bounded_read(process / name, deadline)):
                            return {'inUse': True, 'complete': unreadable == 0, 'unreadableCount': unreadable}
                    except ProcessLookupError:
                        # Kernel threads have no userspace environment: procfs
                        # reports ESRCH for that document even while alive.
                        if not kernel_thread:
                            raise
                with os.scandir(process / 'fd') as entries:
                    for entry in entries:
                        descriptors += 1
                        if descriptors > MAX_DESCRIPTORS or time.monotonic() > deadline:
                            raise InspectionUnavailable('Descriptor inspection limit exceeded.')
                        try:
                            if matches(os.fsencode(os.readlink(entry.path))):
                                return {'inUse': True, 'complete': unreadable == 0, 'unreadableCount': unreadable}
                        except FileNotFoundError:
                            # Closing an individual descriptor is normal and
                            # does not conceal another live descriptor.
                            pass
            except (FileNotFoundError, ProcessLookupError):
                # The process can exit between any two procfs reads. If it is
                # still alive and inspectable, a missing document is a gap.
                try:
                    after, _ = process_state(process, deadline)
                    if after not in (b'Z', b'X', b'x'):
                        unreadable += 1
                except (FileNotFoundError, ProcessLookupError):
                    pass
                except (OSError, ValueError, InspectionUnavailable):
                    unreadable += 1
            except (OSError, ValueError, InspectionUnavailable):
                unreadable += 1
    except (OSError, InspectionUnavailable):
        return {'inUse': False, 'complete': False, 'unreadableCount': max(1, unreadable)}
    return {'inUse': False, 'complete': unreadable == 0, 'unreadableCount': unreadable}


def main():
    try:
        raw = sys.stdin.buffer.read(MAX_INPUT_BYTES + 1)
        if len(raw) > MAX_INPUT_BYTES:
            raise ValueError('Request limit exceeded.')
        result = inspect(json.loads(raw))
    except (OSError, ValueError, TypeError, InspectionUnavailable):
        result = {'inUse': False, 'complete': False, 'unreadableCount': 1}
    print(json.dumps(result, separators=(',', ':')))


if __name__ == '__main__':
    # Docker's daemon owns this ephemeral process. An external helper kill must
    # not leave it running; enforce a process-local wall-clock lifetime as well.
    # Container PID 1 can ignore signals with default dispositions. Install an
    # explicit handler so even a blocked procfs read has a hard lifetime.
    signal.signal(signal.SIGALRM, lambda signum, frame: os._exit(124))
    signal.alarm(MAX_SECONDS + 1)
    main()
