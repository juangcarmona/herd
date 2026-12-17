#!/usr/bin/env python3
"""One-shot, read-only Docker state projection for the Rust node observer."""

import argparse
import json
import os
import re
import stat
import subprocess
import sys
import tempfile
import time
from pathlib import Path


DOCKER = "/usr/bin/docker"
SYSTEMCTL = "/usr/bin/systemctl"
SOURCE = "local-runtime-projection"
FRESHNESS_SECONDS = 30
MAX_CONFIG_BYTES = 16 * 1024
MAX_OUTPUT_BYTES = 32 * 1024
MAX_INSTANCES = 32
SAFE_AGENT_ID = re.compile(r"[a-z][a-z0-9.-]{0,63}\Z")
SAFE_RUNTIME_ID = re.compile(r"[A-Za-z0-9._:-]{1,128}\Z")
CONTAINER_ID = re.compile(r"[0-9a-f]{12,64}\Z")
PILOT_CONTAINERS = {"domusmind", "homeassistant", "mqtt", "zigbee2mqtt", "unbound"}
CONTAINER_STATES = {"running": "active", "exited": "inactive", "created": "inactive", "dead": "failed"}
SYSTEMD_UNITS = {
    "herd-control-plane.service": ("herd", "herd-control-plane", "system"),
    "bastion-ai-qwen4-ninfer.service": ("local-ai-inference", "qwen4-inference", "user"),
}
SYSTEMD_STATES = {"active": "active", "inactive": "inactive", "failed": "failed"}


class ProjectionError(Exception):
    pass


def _reject_duplicate_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ProjectionError("duplicate JSON field")
        result[key] = value
    return result


def _check_path(path):
    if not path.is_absolute() or ".." in path.parts:
        raise ProjectionError("path must be absolute and normalized")
    current = Path("/")
    for part in path.parts[1:-1]:
        current /= part
        try:
            info = os.lstat(current)
        except OSError as exc:
            raise ProjectionError("protected path unavailable") from exc
        if stat.S_ISLNK(info.st_mode) or not stat.S_ISDIR(info.st_mode):
            raise ProjectionError("unsafe path ancestor")
        trusted_tmp = current == Path("/tmp") and info.st_uid == 0 and info.st_mode & stat.S_ISVTX
        if (info.st_uid not in (0, os.geteuid()) or info.st_mode & 0o022) and not trusted_tmp:
            raise ProjectionError("unsafe path ancestor ownership or mode")


def _read_config(path):
    _check_path(path)
    try:
        before = os.lstat(path)
        if (not stat.S_ISREG(before.st_mode) or before.st_uid != os.geteuid()
                or stat.S_IMODE(before.st_mode) != 0o600):
            raise ProjectionError("config must be owned by this user with mode 0600")
        flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_CLOEXEC", 0)
        fd = os.open(path, flags)
        with os.fdopen(fd, "rb") as stream:
            after = os.fstat(stream.fileno())
            if (before.st_dev, before.st_ino) != (after.st_dev, after.st_ino):
                raise ProjectionError("config changed while opening")
            data = stream.read(MAX_CONFIG_BYTES + 1)
        if len(data) > MAX_CONFIG_BYTES:
            raise ProjectionError("config exceeds size limit")
        config = json.loads(data, object_pairs_hook=_reject_duplicate_keys)
    except ProjectionError:
        raise
    except (OSError, ValueError, UnicodeDecodeError) as exc:
        raise ProjectionError("config unavailable or invalid") from exc
    if not isinstance(config, dict) or set(config) != {"node", "outputFile", "runtimes"}:
        raise ProjectionError("config fields rejected")
    node = config["node"]
    output = config["outputFile"]
    runtimes = config["runtimes"]
    if not isinstance(node, str) or not SAFE_AGENT_ID.fullmatch(node):
        raise ProjectionError("node identifier rejected")
    if not isinstance(output, str):
        raise ProjectionError("output path rejected")
    output_path = Path(output)
    _check_path(output_path)
    if not isinstance(runtimes, list) or not 1 <= len(runtimes) <= MAX_INSTANCES:
        raise ProjectionError("runtime allowlist size rejected")
    normalized = []
    seen_instances = set()
    seen_sources = set()
    for item in runtimes:
        if not isinstance(item, dict):
            raise ProjectionError("runtime allowlist entry rejected")
        service_id, instance_id = item.get("serviceId"), item.get("instanceId")
        if (not isinstance(service_id, str) or not SAFE_AGENT_ID.fullmatch(service_id)
                or not isinstance(instance_id, str) or not SAFE_AGENT_ID.fullmatch(instance_id)):
            raise ProjectionError("runtime identifier rejected")
        if instance_id in seen_instances:
            raise ProjectionError("duplicate runtime allowlist entry")
        seen_instances.add(instance_id)
        legacy_container = set(item) == {"serviceId", "instanceId", "containerName"}
        selected_container = set(item) == {"runtimeKind", "serviceId", "instanceId", "containerName"}
        if legacy_container or selected_container:
            container_name = item["containerName"]
            if (selected_container and item["runtimeKind"] != "container"
                    or not isinstance(container_name, str) or container_name not in PILOT_CONTAINERS):
                raise ProjectionError("runtime identifier rejected")
            runtime_kind = "container"
            source_id = container_name
        elif set(item) == {"runtimeKind", "serviceId", "instanceId", "unitName"}:
            unit_name = item["unitName"]
            if (item["runtimeKind"] != "systemd" or not isinstance(unit_name, str)
                    or unit_name not in SYSTEMD_UNITS):
                raise ProjectionError("runtime identifier rejected")
            if SYSTEMD_UNITS[unit_name][:2] != (service_id, instance_id):
                raise ProjectionError("systemd selection identity rejected")
            runtime_kind = "systemd"
            source_id = unit_name
        else:
            raise ProjectionError("runtime allowlist entry rejected")
        if source_id in seen_sources:
            raise ProjectionError("duplicate runtime allowlist entry")
        seen_sources.add(source_id)
        normalized.append({
            "serviceId": service_id,
            "instanceId": instance_id,
            "runtimeKind": runtime_kind,
            "sourceId": source_id,
        })
    return node, output_path, normalized


def _inspect(container_name):
    try:
        result = subprocess.run(
            [DOCKER, "inspect", "--format", "{{.Id}}|{{.State.Status}}", container_name],
            stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
            timeout=2, check=False, env={"PATH": "/usr/bin:/bin", "LANG": "C"}, close_fds=True,
        )
    except (OSError, subprocess.TimeoutExpired):
        return None, "unknown"
    output = result.stdout
    if result.returncode != 0 or len(output) > 160:
        return None, "unknown"
    try:
        text = output.decode("ascii").strip()
        runtime_id, raw_state = text.split("|", 1)
    except (UnicodeDecodeError, ValueError):
        return None, "unknown"
    if not CONTAINER_ID.fullmatch(runtime_id) or not SAFE_RUNTIME_ID.fullmatch(raw_state):
        return None, "unknown"
    return runtime_id, CONTAINER_STATES.get(raw_state, "unknown")


def _inspect_systemd(unit_name):
    selection = SYSTEMD_UNITS.get(unit_name)
    if selection is None:
        return None, "unknown"
    _, _, manager_scope = selection
    command = [SYSTEMCTL]
    env = {"PATH": "/usr/bin:/bin", "LANG": "C"}
    if manager_scope == "user":
        uid = os.getuid()
        runtime_directory = f"/run/user/{uid}"
        command.extend(["--user"])
        env["XDG_RUNTIME_DIR"] = runtime_directory
        env["DBUS_SESSION_BUS_ADDRESS"] = f"unix:path={runtime_directory}/bus"
    elif manager_scope == "system":
        command.append("--system")
    else:
        return None, "unknown"
    command.extend(["show", "--no-pager", "--property=Id", "--property=ActiveState", unit_name])
    try:
        result = subprocess.run(
            command,
            stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
            timeout=2, check=False, env=env, close_fds=True,
        )
    except (OSError, subprocess.TimeoutExpired):
        return None, "unknown"
    output = result.stdout
    if result.returncode != 0 or len(output) > 256:
        return None, "unknown"
    try:
        lines = output.decode("ascii").split("\n")
    except UnicodeDecodeError:
        return None, "unknown"
    if lines and lines[-1] == "":
        lines.pop()
    properties = {}
    for line in lines:
        if line.count("=") != 1:
            return None, "unknown"
        key, value = line.split("=", 1)
        if key not in {"Id", "ActiveState"} or key in properties:
            return None, "unknown"
        properties[key] = value
    if len(properties) != 2 or properties.get("Id") != unit_name:
        return None, "unknown"
    state = SYSTEMD_STATES.get(properties["ActiveState"], "unknown")
    return (unit_name, state) if state != "unknown" else (None, "unknown")


def _projection(node, runtimes):
    records = []
    for item in runtimes:
        if item["runtimeKind"] == "systemd":
            runtime_id, state = _inspect_systemd(item["sourceId"])
        else:
            runtime_id, state = _inspect(item["sourceId"])
        records.append({
            "serviceId": item["serviceId"],
            "instanceId": item["instanceId"],
            "node": node,
            "runtimeKind": item["runtimeKind"],
            "runtimeId": runtime_id,
            "state": state,
            "evidenceSource": SOURCE,
            "observedAtMs": time.time_ns() // 1_000_000,
            "freshnessSeconds": FRESHNESS_SECONDS,
        })
    return {"node": node, "runtimes": records}


def _publish(path, projection):
    _check_path(path)
    parent = path.parent
    try:
        parent_info = os.lstat(parent)
        if not stat.S_ISDIR(parent_info.st_mode) or parent_info.st_uid not in (0, os.geteuid()) or parent_info.st_mode & 0o022:
            raise ProjectionError("unsafe output directory")
        try:
            existing = os.lstat(path)
            if not stat.S_ISREG(existing.st_mode) or existing.st_uid != os.geteuid() or stat.S_IMODE(existing.st_mode) != 0o600:
                raise ProjectionError("existing output must be owned by this user with mode 0600")
        except FileNotFoundError:
            pass
        encoded = (json.dumps(projection, separators=(",", ":"), ensure_ascii=True) + "\n").encode("ascii")
        if len(encoded) > MAX_OUTPUT_BYTES:
            raise ProjectionError("projection exceeds size limit")
        fd, temporary = tempfile.mkstemp(prefix=".node-runtime-projection-", dir=parent)
        try:
            os.fchmod(fd, 0o600)
            with os.fdopen(fd, "wb") as stream:
                stream.write(encoded)
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temporary, path)
            directory_fd = os.open(parent, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0))
            try:
                os.fsync(directory_fd)
            finally:
                os.close(directory_fd)
        finally:
            try:
                os.unlink(temporary)
            except FileNotFoundError:
                pass
    except ProjectionError:
        raise
    except OSError as exc:
        raise ProjectionError("projection could not be published") from exc


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", required=True, type=Path)
    parser.add_argument("--once", action="store_true", required=True)
    args = parser.parse_args(argv)
    try:
        node, output_path, runtimes = _read_config(args.config)
        _publish(output_path, _projection(node, runtimes))
    except ProjectionError as exc:
        print(str(exc), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
