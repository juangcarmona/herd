#!/usr/bin/env python3
"""Execute role-scoped diagnostic argv without a shell; retain private receipts."""

import argparse
import datetime
import ipaddress
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import time
import uuid

from network_discovery import connected_source, load_targets

OUTPUT_LIMIT = 16384
BASE = [("whoami", []), ("hostname", [])]
NETWORK = [("ip", prefix + [noun, "show"]) for noun in ("address", "route", "neigh", "link") for prefix in ([], ["-j"])]
NETWORK += [("ss", [option]) for option in ("-ltn", "-ltnp", "-lun", "-lunp")]
HOST = [("df", ["-h"]), ("df", ["-i"]), ("free", ["-h"]), ("uptime", []),
        ("nvidia-smi", ["--query-gpu=name,memory.used,memory.total,utilization.gpu", "--format=csv,noheader,nounits"]),
        ("systemctl", ["--user", "list-units", "--failed", "--no-pager", "--no-legend"])]
ROLES = {"suri": BASE + HOST, "castor": BASE + HOST, "hawk": BASE + NETWORK, "raven": BASE + NETWORK}


def catalog(agent):
    if agent not in ROLES:
        raise ValueError("Unknown runtime principal")
    result = {"agent": agent, "exact_commands": [{"command": command, "arguments": args} for command, args in ROLES[agent]],
              "timeout_seconds": 10, "output_limit_characters_per_stream": OUTPUT_LIMIT, "shell": False}
    if agent == "hawk":
        result["ping"] = {"arguments": ["-c", "1 or 3", "IPv4 address inside an authorized connected discovery target"]}
    if agent in ("suri", "castor"):
        result["user_unit_status"] = {"command": "systemctl", "arguments": ["--user", "is-active", "NAME.service or NAME.timer or NAME.socket"]}
    return result


def resolve_command(agent, command, arguments, discovery_config=None):
    if agent not in ROLES:
        raise ValueError("Unknown runtime principal")
    if not isinstance(command, str) or not isinstance(arguments, list) or len(arguments) > 16 or not all(isinstance(arg, str) and len(arg) <= 256 for arg in arguments):
        raise ValueError("Invalid argv")
    if (command, arguments) in ROLES[agent]:
        return [command, *arguments]
    if agent in ("suri", "castor") and command == "systemctl" and len(arguments) == 3 and arguments[:2] == ["--user", "is-active"]:
        if re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.@:-]{0,127}\.(service|timer|socket)", arguments[2]):
            return [command, *arguments]
    if agent == "hawk" and command == "ping" and len(arguments) == 3 and arguments[:2] in (["-c", "1"], ["-c", "3"]) and discovery_config:
        address = ipaddress.IPv4Address(arguments[2])
        for target in load_targets(discovery_config):
            network = ipaddress.IPv4Network(target["cidr"])
            if address in network.hosts():
                connected_source(target)
                count = arguments[1]
                return ["ping", "-n", "-c", count, "-W", "1", "-w", str(int(count) + 1), "-I", target["interface"], str(address)]
        raise ValueError("Ping destination is outside the operator-authorized connected targets")
    raise ValueError("Command or argv is outside this agent's diagnostic grants. Use ListCommands.")


def output_text(value):
    if isinstance(value, bytes):
        value = value.decode(errors="replace")
    return (value or "")[:OUTPUT_LIMIT]


def execute(agent, command, arguments, discovery_config=None):
    timestamp = datetime.datetime.now(datetime.timezone.utc).isoformat()
    receipt = {"id": uuid.uuid4().hex, "timestamp_utc": timestamp, "agent": agent,
               "requested": {"command": command, "arguments": arguments}, "executed": False}
    try:
        argv = resolve_command(agent, command, arguments, discovery_config)
        executable = shutil.which(argv[0])
        if executable is None:
            raise ValueError("Authorized executable is unavailable on this host")
    except (ValueError, OSError, subprocess.SubprocessError) as error:
        return {**receipt, "status": "denied", "reason": str(error) if isinstance(error, ValueError) else type(error).__name__}
    root = Path(os.environ.get("XDG_STATE_HOME") or str(Path.home() / ".local" / "state")) / "herd" / "commands"
    try:
        root.mkdir(parents=True, exist_ok=True, mode=0o700)
        stream = os.fdopen(os.open(root / (receipt["id"] + ".json"), os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w")
        stream.write(json.dumps({**receipt, "status": "starting"})); stream.flush()
    except OSError:
        return {**receipt, "status": "unavailable", "reason": "Private command receipt could not be created; command was not started"}
    started = time.monotonic()
    try:
        try:
            result = subprocess.run([executable, *argv[1:]], stdin=subprocess.DEVNULL, capture_output=True,
                                    text=True, encoding="utf-8", errors="replace", timeout=10, check=False)
            receipt.update(status="completed", executed=True, argv=[executable, *argv[1:]], exit_code=result.returncode,
                           stdout=output_text(result.stdout), stderr=output_text(result.stderr),
                           output_truncated=len(result.stdout) > OUTPUT_LIMIT or len(result.stderr) > OUTPUT_LIMIT)
        except subprocess.TimeoutExpired as error:
            receipt.update(status="timed_out", executed=True, argv=[executable, *argv[1:]], exit_code=None,
                           stdout=output_text(error.stdout), stderr=output_text(error.stderr))
        except OSError as error:
            receipt.update(status="unavailable", reason=type(error).__name__)
        receipt["elapsed_seconds"] = round(time.monotonic() - started, 3)
        try:
            stream.seek(0); stream.truncate(); stream.write(json.dumps(receipt)); stream.flush()
        except OSError:
            receipt["audit_error"] = "Receipt update failed; inspect executed and exit_code for the command outcome"
    finally:
        try:
            stream.close()
        except OSError:
            receipt["audit_error"] = "Receipt close failed; inspect executed and exit_code for the command outcome"
    return receipt


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--agent", required=True, choices=ROLES)
    parser.add_argument("--list", action="store_true")
    parser.add_argument("--command")
    parser.add_argument("--arguments-json", default="[]")
    parser.add_argument("--discovery-config")
    args = parser.parse_args()
    try:
        result = catalog(args.agent) if args.list else execute(args.agent, args.command, json.loads(args.arguments_json), args.discovery_config)
        print(json.dumps(result))
    except (ValueError, OSError):
        print(json.dumps({"status": "unavailable", "executed": False, "reason": "Invalid diagnostic command request"}))


if __name__ == "__main__":
    main()
