#!/usr/bin/env python3
"""Collect a read-only local snapshot; output can contain operational metadata."""
import datetime
import csv
import io
import json
import os
import subprocess


def run(args):
    try:
        result = subprocess.run(args, capture_output=True, text=True, timeout=15, check=True)
        return {"status": "ok", "value": result.stdout.strip()}
    except (OSError, subprocess.SubprocessError) as exc:
        return {"status": "unavailable", "error": type(exc).__name__}


def gpu_snapshot():
    result = run(["nvidia-smi", "--query-gpu=name,memory.used,memory.total,utilization.gpu", "--format=csv,noheader,nounits"])
    if result["status"] != "ok":
        return result
    try:
        devices = []
        for name, used, total, utilization in csv.reader(io.StringIO(result["value"]), skipinitialspace=True):
            device = {"name": name, "memory_used_mib": int(used), "memory_total_mib": int(total), "utilization_percent": int(utilization)}
            if not (0 <= device["memory_used_mib"] <= device["memory_total_mib"] and 0 <= device["utilization_percent"] <= 100):
                raise ValueError("Invalid GPU measurements")
            devices.append(device)
        if not devices:
            raise ValueError("No devices")
        return {"status": "ok", "devices": devices}
    except (ValueError, csv.Error):
        return {"status": "unavailable", "error": "UnparseableGpuMeasurements"}


def filesystem(path):
    try:
        s = os.statvfs(path)
        return {"path": path, "bytes_total": s.f_blocks * s.f_frsize,
                "bytes_available": s.f_bavail * s.f_frsize,
                "inodes_total": s.f_files, "inodes_available": s.f_favail}
    except OSError:
        return {"path": path, "status": "unavailable"}


def capacity_alerts(filesystems):
    alerts = []
    for fs in filesystems:
        for label, total_key, available_key, warning in (
            ("disk", "bytes_total", "bytes_available", 80),
            ("inodes", "inodes_total", "inodes_available", 75),
        ):
            total = fs.get(total_key, 0)
            if total <= 0:
                continue
            used = 100 * (total - fs[available_key]) / total
            if used >= warning:
                alerts.append({"path": fs["path"], "resource": label,
                               "severity": "critical" if used >= 90 else "warning",
                               "used_percent": round(used, 1)})
    return alerts


def probe_alerts(snapshot):
    alerts = []
    for fs in snapshot["filesystems"]:
        if fs.get("status") in ("unavailable", "not_mounted"):
            alerts.append({"resource": "filesystem", "path": fs["path"], "status": fs["status"]})
    for name in ("gpu", "containers", "runner_services"):
        if snapshot[name].get("status") != "ok":
            alerts.append({"resource": name, "status": "unavailable"})
    return alerts


def main():
    extra_mounts = [p for p in os.environ.get("SURICATA_EXTRA_MOUNTS", "").split(os.pathsep) if p]
    extra_filesystems = [filesystem(p) if os.path.ismount(p) else {"path": p, "status": "not_mounted"} for p in extra_mounts]
    data = {"timestamp_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
            "host": os.uname().nodename,
            "filesystems": [filesystem("/"), filesystem("/tmp"), *extra_filesystems],
            "gpu": gpu_snapshot(),
            "containers": run(["docker", "ps", "--format", "{{.Names}}\t{{.Status}}"]),
            "runner_services": run(["systemctl", "list-units", "--all", "--type=service", "--no-legend", "actions.runner.*"])}
    data["capacity_alerts"] = capacity_alerts(data["filesystems"])
    data["probe_alerts"] = probe_alerts(data)
    print(json.dumps(data, indent=2))


if __name__ == "__main__":
    main()
