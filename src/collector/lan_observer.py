#!/usr/bin/env python3
"""One short-lived process: paced ICMP presence on one pinned, directly connected LAN."""

from datetime import datetime, timezone
import fcntl
import ipaddress
import json
import os
from pathlib import Path
import resource
import secrets
import select
import socket
import struct
import subprocess
import sys
import tempfile
import time

from network_scope import IDENTIFIER, connected_source, unique_object, validate_target

MIN_INTERVAL = 300
FULL_INTERVAL = 900
PACKETS_PER_SECOND = 10
BUDGET_SECONDS = 30
MEMORY_LIMIT_BYTES = 96 * 1024 * 1024
CPU_LIMIT_SECONDS = 5
STATE = Path.home() / ".local/state/herd/lan-observer/state.json"


def timestamp():
    return datetime.now(timezone.utc).isoformat()


def validate_grant(grant):
    if not isinstance(grant, dict) or set(grant) != {"hostname", "target"}:
        raise ValueError("Expected one pinned host and target")
    if not isinstance(grant["hostname"], str) or not IDENTIFIER.fullmatch(grant["hostname"]):
        raise ValueError("Invalid pinned hostname")
    network = validate_target(grant["target"])
    if grant["target"]["interface"].startswith(("wg", "tun", "tap", "docker", "br-", "lo")):
        raise ValueError("Observer requires an explicit physical LAN interface")
    return network


def ip_json(*args):
    result = subprocess.run(["ip", "-j", *args], capture_output=True, text=True, timeout=5, check=True)
    if len(result.stdout) > 262144:
        raise ValueError("Oversized network observation")
    data = json.loads(result.stdout)
    if not isinstance(data, list) or not all(isinstance(item, dict) for item in data):
        raise ValueError("Invalid network observation")
    if len(data) > 512:
        raise ValueError("Network observation entry limit exceeded")
    return data


def checksum(data):
    if len(data) % 2:
        data += b"\x00"
    total = sum(struct.unpack("!" + "H" * (len(data) // 2), data))
    while total >> 16:
        total = (total & 65535) + (total >> 16)
    return ~total & 65535


def echo_packet(sequence, nonce):
    header = struct.pack("!BBHHH", 8, 0, 0, 0, sequence)
    return struct.pack("!BBHHH", 8, 0, checksum(header + nonce), 0, sequence) + nonce


def matching_reply(packet, peer, sent, nonce):
    if len(packet) != 8 + len(nonce) or packet[:2] != b"\x00\x00" or packet[8:] != nonce:
        return False
    sequence = struct.unpack("!H", packet[6:8])[0]
    return sent.get(sequence) == peer


def probe(addresses, source):
    if len(addresses) > 254 or len(set(addresses)) != len(addresses):
        raise ValueError("Too many or duplicate probe addresses")
    started = time.monotonic()
    sent, replies = {}, set()
    nonce = secrets.token_bytes(12)
    next_send, drain_until = started, None
    receive_count, failed_sends = 0, 0
    drained = False
    # Linux ping sockets use the existing ping_group_range policy; no raw socket or sudo.
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM, socket.IPPROTO_ICMP) as connection:
        connection.bind((source, 0))
        connection.setblocking(False)
        index = 0
        while time.monotonic() - started < BUDGET_SECONDS and receive_count < 2048:
            current = time.monotonic()
            if index < len(addresses) and current >= next_send:
                try:
                    connection.sendto(echo_packet(index, nonce), (addresses[index], 0))
                    sent[index] = addresses[index]
                except OSError:
                    failed_sends += 1
                index += 1
                next_send = time.monotonic() + 1 / PACKETS_PER_SECOND
            if index == len(addresses) and drain_until is None:
                drain_until = time.monotonic() + 0.7
            if drain_until is not None and time.monotonic() >= drain_until:
                drained = True
                break
            wait = max(0, min(0.1, next_send - time.monotonic())) if index < len(addresses) else 0.05
            if select.select([connection], [], [], wait)[0]:
                receive_count += 1
                try:
                    packet, peer = connection.recvfrom(1024)
                except OSError:
                    continue
                if matching_reply(packet, peer[0], sent, nonce):
                    replies.add(peer[0])
    return {"status": "completed" if drained and len(sent) == len(addresses) and receive_count < 2048 else "partial",
            "devices": [{"address": address, "icmp_reply": True} for address in sorted(replies, key=ipaddress.ip_address)],
            "probed_addresses": list(sent.values()), "packets_sent": len(sent), "failed_sends": failed_sends,
            "elapsed_seconds": round(time.monotonic() - started, 3)}


def choose_scan(previous, neighbors, network, current_time):
    elapsed = current_time - previous.get("last_attempt_unix", 0)
    if elapsed < MIN_INTERVAL:
        return "cached", []
    if current_time - previous.get("last_full_attempt_unix", 0) >= FULL_INTERVAL:
        return "full", [str(address) for address in network.hosts()]
    known = set(previous.get("known_addresses", [])) | {item.get("dst") for item in neighbors if item.get("lladdr")}
    addresses = []
    for address in known:
        try:
            parsed = ipaddress.IPv4Address(address)
        except (ValueError, TypeError):
            continue
        if parsed in network and parsed not in (network.network_address, network.broadcast_address):
            addresses.append(str(parsed))
    return "known", sorted(addresses, key=ipaddress.ip_address)[:64]


def load_state(path, grant):
    if not path.exists():
        return {}
    if path.stat().st_size > 65536:
        raise ValueError("Oversized observer state")
    state = json.loads(path.read_text(), object_pairs_hook=unique_object)
    return state if state.get("grant") == grant else {}


def save_state(path, state):
    fd, temporary = tempfile.mkstemp(dir=path.parent, prefix=".observer-")
    try:
        with os.fdopen(fd, "w") as stream:
            json.dump(state, stream)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def active_lan(grant, neighbors, path=STATE):
    network = validate_grant(grant)
    if socket.gethostname().casefold() != grant["hostname"].casefold():
        raise ValueError("Pinned observer hostname mismatch")
    source = connected_source(grant["target"])  # Before cache creation or any network packet.
    path.parent.mkdir(parents=True, mode=0o700, exist_ok=True)
    os.chmod(path.parent, 0o700)
    with open(path.parent / "observer.lock", "a") as lock:
        os.chmod(lock.name, 0o600)
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            return {"status": "already_running", "target": grant["target"]}
        previous = load_state(path, grant)
        current_time = time.time()
        mode, addresses = choose_scan(previous, neighbors, network, current_time)
        base = {"target": grant["target"], "scan_type": mode, "interval_seconds": MIN_INTERVAL,
                "full_interval_seconds": FULL_INTERVAL, "packets_per_second_limit": PACKETS_PER_SECOND,
                "budget_seconds": BUDGET_SECONDS, "method": "icmp_echo", "tcp_ports_probed": [],
                "memory_limit_mib": MEMORY_LIMIT_BYTES // 1048576, "cpu_limit_seconds": CPU_LIMIT_SECONDS,
                "coverage": "One scoped IPv4 LAN. ICMP silence does not prove offline; cached neighbors remain hints."}
        if mode == "cached":
            return {**base, "status": "cached", "last_attempt_at": previous.get("last_attempt_at"), "last_scan": previous.get("last_result")}
        # Record the attempt first, including failures; repeated calls cannot bypass the local cooldown.
        state = {**previous, "grant": grant, "last_attempt_unix": current_time, "last_attempt_at": timestamp()}
        if mode == "full":
            state["last_full_attempt_unix"] = current_time
        save_state(path, state)
        before = resource.getrusage(resource.RUSAGE_SELF)
        try:
            result = probe(addresses, source)
        except OSError as error:
            return {**base, "status": "unavailable", "reason": type(error).__name__}
        after = resource.getrusage(resource.RUSAGE_SELF)
        result.update(base, timestamp_utc=timestamp(), addresses_considered=len(addresses),
                      cpu_seconds=round(after.ru_utime + after.ru_stime - before.ru_utime - before.ru_stime, 6),
                      peak_rss_kib=after.ru_maxrss)
        state["known_addresses"] = sorted(set(previous.get("known_addresses", [])) |
                                           {item["address"] for item in result["devices"]}, key=ipaddress.ip_address)[:254]
        state["last_result"] = result
        save_state(path, state)
        return result


def collect(grant):
    result = {"hostname": socket.gethostname(), "sources": {}, "errors": {}}
    probes = {"interfaces": lambda: [{key: item[key] for key in ("ifname", "address", "operstate", "addr_info") if key in item}
                                     for item in ip_json("address", "show")],
              "routes": lambda: [{key: item[key] for key in ("dst", "gateway", "dev", "scope", "prefsrc") if key in item}
                                 for item in ip_json("route", "show")],
              "neighbors": lambda: ip_json("neigh", "show")}
    for name, function in probes.items():
        try:
            result["sources"][name] = function()
        except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as error:
            result["errors"][name] = type(error).__name__
    try:
        result["sources"]["active_lan"] = active_lan(grant, result["sources"].get("neighbors", []))
        result["sources"]["neighbors"] = ip_json("neigh", "show")
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as error:
        result["errors"]["active_lan"] = type(error).__name__
    return result


if __name__ == "__main__":
    resource.setrlimit(resource.RLIMIT_AS, (MEMORY_LIMIT_BYTES, MEMORY_LIMIT_BYTES))
    resource.setrlimit(resource.RLIMIT_CPU, (CPU_LIMIT_SECONDS, CPU_LIMIT_SECONDS))
    print(json.dumps(collect(json.loads(sys.argv[1], object_pairs_hook=unique_object))))
