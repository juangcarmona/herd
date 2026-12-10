#!/usr/bin/env python3
"""Bounded host discovery on operator-allowlisted, directly connected home networks."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import datetime
import errno
import ipaddress
import json
from pathlib import Path
import socket
import subprocess
import time

from network_scope import IDENTIFIER, INTERFACE, PRIVATE_NETWORKS, connected_source, unique_object, validate_target

PORTS = (22, 80, 443)


def load_targets(path):
    if Path(path).stat().st_size > 16384:
        raise ValueError("Discovery configuration exceeds 16 KiB")
    config = json.loads(Path(path).read_text(), object_pairs_hook=unique_object)
    if not isinstance(config, dict) or set(config) != {"version", "targets"} or config["version"] != 1:
        raise ValueError("Invalid discovery configuration")
    targets = config["targets"]
    if not isinstance(targets, list) or not 1 <= len(targets) <= 8:
        raise ValueError("Declare between one and eight discovery targets")
    ids, networks = set(), set()
    for target in targets:
        network = validate_target(target)
        if target["id"] in ids or network in networks:
            raise ValueError("Duplicate target or subnet")
        ids.add(target["id"])
        networks.add(network)
    return targets


def probe_host(address, interface, source, deadline):
    if time.monotonic() >= deadline:
        return {"address": address, "status": "not_probed", "reason": "budget_exhausted"}
    icmp_reply = False
    unavailable = False
    try:
        result = subprocess.run(["ping", "-n", "-c", "1", "-W", "1", "-w", "1", "-I", interface, address],
                                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=2, check=False)
        icmp_reply = result.returncode == 0
        unavailable = result.returncode not in (0, 1)
    except (OSError, subprocess.SubprocessError):
        unavailable = True
    ports = []
    tcp_response = False
    for port in PORTS:
        if time.monotonic() >= deadline:
            return {"address": address, "status": "partial", "icmp_reply": icmp_reply,
                    "tcp_open_ports": ports, "tcp_response": tcp_response, "icmp_unavailable": unavailable}
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as connection:
                connection.settimeout(0.2)
                connection.bind((source, 0))
                code = connection.connect_ex((address, port))
                if code == 0:
                    ports.append(port)
                    tcp_response = True
                elif code == errno.ECONNREFUSED:
                    tcp_response = True
        except OSError:
            continue
    return {"address": address, "status": "responded" if icmp_reply or tcp_response else "no_response",
            "icmp_reply": icmp_reply, "tcp_open_ports": ports, "tcp_response": tcp_response,
            "icmp_unavailable": unavailable}


def discover(target):
    source = connected_source(target)  # Validate the current route before sending any discovery traffic.
    started = time.monotonic()
    addresses = [str(address) for address in ipaddress.IPv4Network(target["cidr"]).hosts()]
    with ThreadPoolExecutor(max_workers=24) as pool:
        results = list(pool.map(lambda address: probe_host(address, target["interface"], source, started + 30), addresses))
    return {
        "status": "partial" if any(r["status"] in ("partial", "not_probed") for r in results) else "completed",
        "timestamp_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "target": target, "addresses_considered": len(addresses), "elapsed_seconds": round(time.monotonic() - started, 2),
        "methods": {"icmp_echo": True, "tcp_connect_ports": list(PORTS), "concurrency": 24, "budget_seconds": 30},
        "devices": [result for result in results if result["status"] == "responded" or result.get("icmp_reply") or result.get("tcp_response")],
        "unanswered_count": sum(r["status"] == "no_response" for r in results),
        "incomplete_count": sum(r["status"] in ("partial", "not_probed") for r in results),
        "icmp_unavailable_count": sum(r.get("icmp_unavailable", False) for r in results),
        "coverage": "Discovery hints only. Silence does not prove offline. No service banners, OS identification, vulnerability tests, login attempts or management authorization. Other homes, routed networks and VPN health remain unknown.",
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", required=True)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--list", action="store_true")
    action.add_argument("--target")
    args = parser.parse_args()
    try:
        targets = load_targets(args.config)
        if args.list:
            print(json.dumps({"targets": targets, "scope": "Operator-allowlisted directly connected IPv4 networks only"}))
        else:
            target = next((target for target in targets if target["id"] == args.target), None)
            if target is None:
                raise ValueError("Unknown discovery target")
            print(json.dumps(discover(target)))
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        print(json.dumps({"status": "unavailable", "error": str(error) if isinstance(error, ValueError) else type(error).__name__}))


if __name__ == "__main__":
    main()
