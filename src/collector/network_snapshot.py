#!/usr/bin/env python3
"""Read passive local kernel network state. Output is private operational metadata."""

import datetime
import json
import os
import subprocess

MAX_ENTRIES = 128
MAX_OUTPUT = 262144
PROBES = {
    "interfaces": (["ip", "-j", "address", "show"], ("ifname", "operstate", "flags")),
    "routes": (["ip", "-j", "route", "show"], ("dst", "gateway", "dev", "protocol", "scope", "type")),
    "neighbors": (["ip", "-j", "neigh", "show"], ("dst", "dev", "lladdr", "state")),
}


def probe(command, fields):
    try:
        result = subprocess.run(command, capture_output=True, text=True, timeout=5, check=True)
        if len(result.stdout) > MAX_OUTPUT:
            raise ValueError("Oversized probe output")
        entries = json.loads(result.stdout)
        if not isinstance(entries, list) or not all(isinstance(item, dict) for item in entries):
            raise ValueError("Unexpected probe shape")
        return {"status": "ok", "entries": [{key: item[key] for key in fields if key in item}
                for item in entries[:MAX_ENTRIES]], "truncated": len(entries) > MAX_ENTRIES}
    except (OSError, subprocess.SubprocessError, ValueError) as error:
        return {"status": "unavailable", "error": type(error).__name__}


def collect():
    return {
        "timestamp_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "host": os.uname().nodename,
        "method": "passive_local_kernel_state",
        **{name: probe(command, fields) for name, (command, fields) in PROBES.items()},
        "coverage": {
            "remote_sensors": False, "active_scan": False, "firewall_inspected": False,
            "vpn_health": "unknown", "management_authority": False,
            "note": "Cached neighbors may be stale or incomplete. Missing devices are unknown, not offline. Routes do not prove reachability or VPN health.",
        },
    }


if __name__ == "__main__":
    print(json.dumps(collect()))
