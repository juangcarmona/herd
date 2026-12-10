#!/usr/bin/env python3
"""Persistent, read-only household observations. Configuration is operator-owned, never model input."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import fcntl
import hashlib
import ipaddress
import json
import os
from pathlib import Path
import re
import shlex
import subprocess
import tempfile

from network_discovery import IDENTIFIER, PRIVATE_NETWORKS, discover, load_targets, unique_object, validate_target
from remote_observer import collect

STATE = Path.home() / ".local/state/herd/network/map.json"
MAC = re.compile(r"(?:[0-9a-f]{2}:){5}[0-9a-f]{2}\Z")


def now():
    return datetime.now(timezone.utc).isoformat()


def private_address(value):
    address = ipaddress.IPv4Address(value)
    if not any(address in network for network in PRIVATE_NETWORKS):
        raise ValueError("Remote observers require explicit private IPv4 addresses")
    return str(address)


def load_config(path):
    path = Path(path)
    if path.stat().st_size > 16384 or path.stat().st_mode & 0o022:
        raise ValueError("Observer configuration must be small and not group/world writable")
    config = json.loads(path.read_text(), object_pairs_hook=unique_object)
    required_fields = {"version", "discovery_config", "local_target", "site", "remotes"}
    if not required_fields <= set(config) or set(config) - required_fields - {"operator_notes"} or config["version"] != 1:
        raise ValueError("Invalid observer configuration")
    notes = config.get("operator_notes", [])
    if not isinstance(notes, list) or len(notes) > 20 or any(not isinstance(note, str) or len(note) > 512 for note in notes):
        raise ValueError("Invalid operator notes")
    if config["site"] not in ("home-a", "home-b"):
        raise ValueError("Invalid site")
    targets = load_targets(config["discovery_config"])
    if config["local_target"] not in {target["id"] for target in targets}:
        raise ValueError("Unknown local discovery target")
    if not isinstance(config["remotes"], list) or len(config["remotes"]) > 4:
        raise ValueError("At most four fixed remote observers")
    ids = set()
    required = {"id", "hostname", "address", "user", "site", "home_services"}
    for remote in config["remotes"]:
        if not required <= set(remote) or set(remote) - required - {"jump", "known_hosts", "interface_address", "identity_file", "active_target"}:
            raise ValueError("Unknown remote observer field")
        if any(not isinstance(remote[key], str) or not IDENTIFIER.fullmatch(remote[key]) for key in ("id", "hostname", "user", "site")):
            raise ValueError("Invalid remote identity")
        if remote["id"] in ids or type(remote["home_services"]) is not bool:
            raise ValueError("Duplicate remote or invalid service flag")
        if remote["site"] not in ("home-a", "home-b"):
            raise ValueError("Unknown remote site")
        ids.add(remote["id"])
        private_address(remote["address"])
        if "jump" in remote:
            parts = remote["jump"].split("@")
            if len(parts) != 2 or not IDENTIFIER.fullmatch(parts[0]):
                raise ValueError("Invalid jump profile")
            private_address(parts[1])
        if "interface_address" in remote:
            private_address(remote["interface_address"])
        if "known_hosts" in remote and not Path(remote["known_hosts"]).is_absolute():
            raise ValueError("Known hosts path must be absolute")
        if "identity_file" in remote:
            key = Path(remote["identity_file"])
            if not key.is_absolute() or key.stat().st_mode & 0o077:
                raise ValueError("Observer identity must be an absolute private key reference")
        if "active_target" in remote:
            validate_target(remote["active_target"])
            if remote["active_target"]["id"] in ids or remote["active_target"]["id"] == config["local_target"]:
                raise ValueError("Duplicate active target ID")
            ids.add(remote["active_target"]["id"])
    return config, next(target for target in targets if target["id"] == config["local_target"])


def remote_collect(profile):
    args = ["ssh", "-o", "BatchMode=yes", "-o", "StrictHostKeyChecking=yes", "-o", "ConnectTimeout=5",
            "-o", "ConnectionAttempts=1", "-o", "ForwardAgent=no", "-o", "ClearAllForwardings=yes"]
    if profile.get("known_hosts"):
        args += ["-o", "UserKnownHostsFile=" + profile["known_hosts"]]
    if profile.get("jump"):
        args += ["-J", profile["jump"]]
    if profile.get("identity_file"):
        args += ["-o", "IdentitiesOnly=yes", "-i", profile["identity_file"]]
    options = {"home_services": profile["home_services"], "interface_address": profile.get("interface_address")}
    if profile.get("active_target"):
        command, program = "herd-observe", ""  # The enrolled key pins the entire program and grant remotely.
    else:
        command, program = "python3 - " + shlex.quote(json.dumps(options)), Path(__file__).with_name("remote_observer.py").read_text()
    args += [profile["user"] + "@" + profile["address"], command]
    result = subprocess.run(args, input=program,
                            capture_output=True, text=True, timeout=60 if profile.get("active_target") else 45)
    if result.returncode:
        reason = "authentication_failed" if "Permission denied" in result.stderr else "ssh_unavailable"
        return {"status": "unavailable", "reason": reason}
    if len(result.stdout) > 2097152:
        raise ValueError("Oversized remote projection")
    data = json.loads(result.stdout)
    if data.get("hostname", "").casefold() != profile["hostname"].casefold():
        return {"status": "unavailable", "reason": "hostname_mismatch"}
    active = data.get("sources", {}).get("active_lan")
    if active:
        try:
            if active.get("target") != profile.get("active_target"):
                raise ValueError("Active observer scope mismatch")
            network = validate_target(profile["active_target"])
            sample = active.get("last_scan") if active.get("status") == "cached" else active
            sample = sample or {}
            if sample and sample.get("target") != profile["active_target"]:
                raise ValueError("Cached active observer scope mismatch")
            probed = sample.get("probed_addresses", [])
            if not isinstance(probed, list) or len(probed) > 254 or len(set(probed)) != len(probed):
                raise ValueError("Invalid active probe scope")
            if any(ipaddress.IPv4Address(address) not in network for address in probed):
                raise ValueError("Probe address outside observer scope")
            if sample.get("status") in ("completed", "partial"):
                observed_at = datetime.fromisoformat(sample["timestamp_utc"])
                if observed_at.tzinfo is None or (observed_at - datetime.now(timezone.utc)).total_seconds() > 300:
                    raise ValueError("Invalid active observation timestamp")
        except (ValueError, KeyError, TypeError):
            del data["sources"]["active_lan"]
            data.setdefault("errors", {})["active_lan"] = "invalid_or_unconfigured_scope"
    return {"status": "observed", **data}


def safe_probe(function, *args):
    try:
        return function(*args)
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as error:
        return {"status": "unavailable", "reason": type(error).__name__}


def reverse_name(address):
    # NSS/DNS names are hints only; bound each lookup so a broken resolver cannot stall collection.
    try:
        result = subprocess.run(["getent", "hosts", private_address(address)], capture_output=True, text=True, timeout=2)
        names = [name[:253] for line in result.stdout[:4096].splitlines() for name in line.split()[1:]]
        return names[:4]
    except (OSError, ValueError, subprocess.SubprocessError):
        return []


def mac(value):
    value = str(value).lower()
    return value if MAC.fullmatch(value) and value != "00:00:00:00:00:00" else None


def observations(config, scan, local, remotes):
    devices = {}
    site = config["site"]
    neighbors = {item.get("dst"): mac(item.get("lladdr")) for item in local.get("sources", {}).get("neighbors", [])}
    for item in scan.get("devices", []):
        address = item["address"]
        hardware = neighbors.get(address)
        key = "mac:" + hardware if hardware else "ip:" + site + ":" + address
        devices[key] = {"id": key, "name": address, "kind": "unknown", "site": site, "addresses": [address],
                        "mac": hardware, "presence": "responded", "presence_source": config["local_target"],
                        "tcp_open_ports": item.get("tcp_open_ports", []), "sources": ["lan_probe"], "identity": "unknown"}
        if hardware:
            devices[key]["randomized_mac_possible"] = bool(int(hardware[:2], 16) & 2)
        if item.get("dns_names"):
            devices[key].update(name=item["dns_names"][0], dns_names=item["dns_names"], identity="dns_reported")
            devices[key]["sources"].append("local_nss_reverse_lookup")
    network = ipaddress.ip_network(scan.get("target", {}).get("cidr", "127.0.0.1/32"))
    active_addresses = {item["address"] for item in scan.get("devices", [])}
    for neighbor in local.get("sources", {}).get("neighbors", []):
        address = neighbor.get("dst")
        hardware = mac(neighbor.get("lladdr"))
        if not address or not hardware or address in active_addresses or ipaddress.ip_address(address) not in network:
            continue
        key = "mac:" + hardware
        devices[key] = {"id": key, "name": address, "kind": "unknown", "site": site, "addresses": [address],
                        "mac": hardware, "presence": "neighbor_cache", "sources": ["cached_neighbor"], "identity": "unknown",
                        "neighbor_states": neighbor.get("state", [])}
    gateways = {route.get("gateway") for route in local.get("sources", {}).get("routes", []) if route.get("dst") == "default"}
    for item in devices.values():
        if gateways.intersection(item["addresses"]):
            item.update(name="Default gateway", kind="router", network_role="default_gateway")

    for profile, result in zip(config["remotes"], remotes):
        sources = result.get("sources", {})
        active = sources.get("active_lan", {})
        if active.get("status") == "cached":
            active = active.get("last_scan") or {}
        target = profile.get("active_target")
        if target is None or active.get("target") != target or active.get("status") not in ("completed", "partial"):
            continue
        network_remote = validate_target(target)
        hardware_by_ip = {n.get("dst"): mac(n.get("lladdr")) for n in sources.get("neighbors", []) if n.get("dev") == target["interface"]}
        for observed in active.get("devices", [])[:254]:
            address = observed.get("address")
            if not observed.get("icmp_reply") or address not in active.get("probed_addresses", []) or ipaddress.ip_address(address) not in network_remote:
                continue
            hardware = hardware_by_ip.get(address)
            key = "mac:" + hardware if hardware else "ip:" + profile["site"] + ":" + address
            devices[key] = {"id": key, "name": address, "kind": "unknown", "site": profile["site"], "addresses": [address],
                            "mac": hardware, "presence": "responded", "presence_source": target["id"],
                            "positive_observed_at": active["timestamp_utc"], "sources": ["active_icmp:" + profile["id"]], "identity": "unknown"}

    hosts = [("bastion", site, local)] + [(profile["id"], profile["site"], result)
                                                       for profile, result in zip(config["remotes"], remotes)]
    for host_id, host_site, result in hosts:
        if "hostname" not in result:
            continue
        interfaces = result.get("sources", {}).get("interfaces", [])
        for interface in interfaces:
            addresses = [a["local"] for a in interface.get("addr_info", []) if a.get("family") == "inet"
                         and a.get("scope") == "global"
                         and any(ipaddress.ip_address(a["local"]) in network for network in PRIVATE_NETWORKS)]
            if not addresses or interface.get("ifname", "").startswith(("docker", "br-", "veth", "wg", "lo")):
                continue
            hardware = mac(interface.get("address"))
            if not hardware:
                continue
            key = "mac:" + hardware
            for provisional in [k for k, d in devices.items() if k.startswith("ip:") and set(d["addresses"]) & set(addresses)]:
                del devices[provisional]
            item = devices.setdefault(key, {"id": key, "addresses": addresses, "sources": []})
            item.update(name=result["hostname"], kind="host", site=host_site, mac=hardware,
                        identity="host_reported", presence="observed",
                        presence_source=config["local_target"] if host_site == site and any(ipaddress.ip_address(a) in network for a in addresses) else host_id)
            item.pop("positive_observed_at", None)  # Host identity is fresh even when the accompanying LAN scan is cached.
            item["sources"].append("fixed_host_observer:" + host_id)
        if host_id != "bastion":
            physical = {i["ifname"] for i in interfaces
                        if not i.get("ifname", "").startswith(("docker", "br-", "veth", "wg", "lo"))}
            sources = result.get("sources", {})
            gateways = {route.get("gateway") for route in sources.get("routes", []) if route.get("dst") == "default"}
            for neighbor in sources.get("neighbors", []):
                address, hardware = neighbor.get("dst"), mac(neighbor.get("lladdr"))
                if not address or not hardware or neighbor.get("dev") not in physical:
                    continue
                parsed = ipaddress.ip_address(address)
                if parsed.version != 4 or not any(parsed in net for net in PRIVATE_NETWORKS):
                    continue
                key = "mac:" + hardware
                item = devices.setdefault(key, {"id": key, "name": address, "kind": "unknown", "site": host_site,
                                               "addresses": [address], "mac": hardware, "presence": "neighbor_cache",
                                               "identity": "unknown", "sources": []})
                item["sources"].append("cached_neighbor:" + host_id)
                if address in gateways and item.get("kind") == "unknown":
                    item.update(name="Default gateway", kind="router", network_role="default_gateway")

    for profile, result in zip(config["remotes"], remotes):
        sources = result.get("sources", {})
        registry = sources.get("home_assistant", {})
        areas = {item["id"]: item.get("name") for item in registry.get("areas", [])}
        entities = registry.get("entities", [])
        cache = sources.get("zigbee_cache", {})
        for entry in registry.get("devices", []):
            identifiers = entry.get("identifiers", [])
            protocol = " ".join(str(identifier) for identifier in identifiers)
            zigbee = re.search(r"0x[0-9a-f]{16}", protocol, re.I) if "zigbee2mqtt" in protocol else None
            hardware = next((mac(value) for kind, value in entry.get("connections", []) if kind == "mac" and mac(value)), None)
            mobile = "mobile_app" in protocol
            if not (zigbee or hardware or mobile):
                continue  # Software integrations and ping entities are not additional physical devices.
            key = "zigbee:" + zigbee[0].lower() if zigbee else "mac:" + hardware if hardware else "ha:" + profile["id"] + ":" + entry["id"]
            item = devices.setdefault(key, {"id": key, "addresses": [], "sources": [], "presence": "registered", "site": None})
            linked = [e for e in entities if e.get("device_id") == entry["id"] and not e.get("disabled_by")]
            kind = "unknown"
            if zigbee:
                kind = "thermostat" if any(e.get("entity_id", "").startswith("climate.") for e in linked) else "bridge" if "bridge" in protocol else "sensor"
                item.update(protocol="zigbee", site=profile["site"], via=profile["id"] + ":zigbee2mqtt")
            elif any(e.get("entity_id", "").startswith("camera.") for e in linked):
                kind = "camera"
            elif mobile:
                kind = "mobile_client"
            name = entry.get("name_by_user") or entry.get("name") or key
            item.update(name=name, manufacturer=entry.get("manufacturer"), model=entry.get("model"),
                        area=areas.get(entry.get("area_id")), identity="registry_reported")
            if item.get("kind") != "host":
                item["kind"] = kind
            item["sources"].append("home_assistant:" + profile["id"])
            if hardware:
                item["mac"] = hardware
            item["registered_address_hints"] = [value for kind, value in identifiers
                                                 if kind == "upnp_host" and isinstance(value, str)][:4]
            item["entities"] = [e["entity_id"] for e in linked if e.get("entity_id", "").startswith(("climate.", "sensor.", "camera."))][:32]
            if zigbee:
                sample = cache.get("devices", {}).get(zigbee[0].lower())
                if sample:
                    item["cached_measurements"] = sample
                    item["measurement_observed_at"] = sample.get("last_seen")
                    item["cache_file_modified_unix"] = cache.get("file_modified_unix")
        for service in sources.get("mdns", {}).get("services", []):
            for item in devices.values():
                if item.get("site") == profile["site"] and set(item["addresses"]) & set(service.get("addresses", [])):
                    item.setdefault("mdns_hints", []).append({k: service[k] for k in ("name", "type", "server", "port", "identity_hints") if k in service})
                    item["mdns_hints"] = item["mdns_hints"][:12]
                    item["sources"] = sorted(set(item["sources"] + ["mdns_self_advertised"]))
    return devices


def update_state(previous, current, coverage, timestamp):
    devices = previous.get("devices", {})
    events = previous.get("changes", [])
    complete = {source for source, value in coverage.items() if value.get("status") == "completed"}
    for key, item in current.items():
        old = devices.get(key)
        if old and item.get("identity", "unknown") == "unknown" and old.get("identity", "unknown") != "unknown":
            for field in ("name", "kind", "identity", "identity_last_observed_at", "manufacturer", "model", "area", "entities"):
                if field in old:
                    item[field] = old[field]
            item["retained_identity_sources"] = old.get("retained_identity_sources", old.get("sources", []))
        elif item.get("identity", "unknown") != "unknown":
            item["identity_last_observed_at"] = timestamp
        event = None
        if old is None:
            event = "first_seen"
        elif old.get("missed_complete_scans", 0) >= 3 and item["presence"] in ("responded", "observed"):
            event = "seen_again"
        elif old.get("addresses") and item["addresses"] and old["addresses"] != item["addresses"]:
            event = "address_changed"
        item.update(first_seen=old["first_seen"] if old else timestamp, last_inventory_observed_at=timestamp)
        if item["presence"] in ("responded", "observed"):
            item.update(last_positive_observation_at=item.pop("positive_observed_at", timestamp), missed_complete_scans=0)
        elif old:
            # Reading a registry or cached sample cannot refresh device liveness.
            for field in ("last_positive_observation_at", "missed_complete_scans", "presence_source"):
                if field in old:
                    item[field] = old[field]
            if old.get("presence") == "not_recently_seen":
                item["presence"] = "not_recently_seen"
        devices[key] = item
        if event:
            events.append({"at": timestamp, "type": event, "device": key, "name": item["name"]})
    for key, item in devices.items():
        fresh = current.get(key)
        if item.get("presence_source") not in complete or (fresh and fresh["presence"] in ("responded", "observed")):
            continue
        probed = coverage[item["presence_source"]].get("probed_addresses")
        if probed is not None and not set(item["addresses"]).intersection(probed):
            continue
        item["missed_complete_scans"] = item.get("missed_complete_scans", 0) + 1
        if item["missed_complete_scans"] >= 3 and item["presence"] != "not_recently_seen":
            item["presence"] = "not_recently_seen"
            events.append({"at": timestamp, "type": "not_recently_seen", "device": key, "name": item["name"]})
        elif item["missed_complete_scans"] < 3:
            item["presence"] = "not_observed_this_scan"
    conflicts = []
    for item in devices.values():
        for address in item.get("registered_address_hints", []):
            for other in current.values():
                if address in other["addresses"] and other.get("mac") and item.get("mac") != other["mac"]:
                    conflicts.append({"type": "registry_address_mac_mismatch", "registry_device": item["id"],
                                      "observed_device": other["id"], "address": address})
    return {"version": 1, "updated_at": timestamp, "coverage": coverage, "devices": devices, "changes": events[-200:],
            "identity_conflicts": conflicts,
            "limits": "Registry identity and mDNS claims are not authentication. Records include provisional IP identities, cached neighbors and retired devices; their count is not a census of unique active hardware. first_seen means first recorded by Herd, not a proven network arrival. No response is not proof of offline. Cached measurements without last_seen have unknown individual freshness. No repair or secret access is granted. IPv6, sleeping clients, non-advertising devices and unobserved segments can be missing."}


def refresh(config, target, previous):
    with ThreadPoolExecutor(max_workers=6) as pool:
        scan_task = pool.submit(safe_probe, discover, target)
        local_task = pool.submit(safe_probe, collect)
        remote_tasks = [pool.submit(safe_probe, remote_collect, profile) for profile in config["remotes"]]
        scan, local = scan_task.result(), local_task.result()
        remotes = [task.result() for task in remote_tasks]
    with ThreadPoolExecutor(max_workers=8) as pool:
        found = scan.get("devices", [])[:64]
        for item, names in zip(found, pool.map(reverse_name, [item["address"] for item in found])):
            item["dns_names"] = names
    coverage = {config["local_target"]: {k: v for k, v in scan.items() if k in ("status", "reason", "elapsed_seconds", "addresses_considered", "unanswered_count")}}
    coverage["bastion"] = {"status": "observed" if "hostname" in local else "unavailable"}
    for profile, result in zip(config["remotes"], remotes):
        coverage[profile["id"]] = {"status": result.get("status"), "site": profile["site"],
                                   "reason": result.get("reason"), "source_errors": result.get("errors", {}),
                                   "sources": sorted(result.get("sources", {}))}
        if profile.get("active_target"):
            active = result.get("sources", {}).get("active_lan", {})
            coverage[profile["active_target"]["id"]] = {key: value for key, value in active.items() if key not in ("devices", "last_scan")}
            coverage[profile["active_target"]["id"]].setdefault("status", "unavailable")
            coverage[profile["active_target"]["id"]]["observer"] = profile["id"]
            if active.get("status") == "cached" and active.get("last_scan"):
                coverage[profile["active_target"]["id"]]["last_scan"] = {key: value for key, value in active["last_scan"].items()
                                                                       if key not in ("devices", "probed_addresses")}
    state = update_state(previous, observations(config, scan, local, remotes), coverage, now())
    state["operator_notes"] = config.get("operator_notes", [])
    state["topology"] = {
        "sites": [{"id": "home-a", "kind": "home"}, {"id": "home-b", "kind": "home"}, {"id": "external-vps", "kind": "vps"}],
        "declared_links": [{"from": "home-a", "to": "external-vps", "transport": "vpn", "health": "unknown"},
                           {"from": "home-b", "to": "external-vps", "transport": "vpn", "health": "unknown"}],
        "observers": [{"id": "bastion", "site": config["site"]}] +
                     [{"id": p["id"], "site": p["site"], "configured_address": p["address"]} for p in config["remotes"]],
        "observed_routes": [{"observer": host_id, "routes": result.get("sources", {}).get("routes", [])}
                            for host_id, result in [("bastion", local)] + [(p["id"], r) for p, r in zip(config["remotes"], remotes)] if "hostname" in result],
        "attachment_limit": "LAN membership does not identify a physical switch or AP port. Zigbee via links come from registry metadata, not radio neighbor measurements."
    }
    return state


def read_state(path):
    if not path.exists():
        return {"status": "not_observed", "devices": {}, "changes": []}
    if path.stat().st_size > 4194304:
        raise ValueError("Oversized persisted map")
    return json.loads(path.read_text())


def save_state(path, state):
    data = json.dumps(state, ensure_ascii=False, indent=2)
    if len(data.encode()) > 4194304 or len(state["devices"]) > 1024:
        raise ValueError("Network map capacity exceeded; preserve previous map")
    fd, temporary = tempfile.mkstemp(dir=path.parent, prefix=".map-")
    try:
        with os.fdopen(fd, "w") as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def map_page(state, offset=0, limit=32):
    if offset < 0 or not 1 <= limit <= 32:
        raise ValueError("Invalid map page")
    devices = list(state.get("devices", {}).items())
    result = {key: value for key, value in state.items() if key not in ("devices", "changes")}
    result.update(devices=dict(devices[offset:offset + limit]), devices_total=len(devices),
                  next_offset=offset + limit if offset + limit < len(devices) else None,
                  changes=state.get("changes", [])[-20:], changes_retained=len(state.get("changes", [])))
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", required=True)
    parser.add_argument("--refresh", action="store_true")
    parser.add_argument("--offset", type=int, default=0)
    parser.add_argument("--limit", type=int, default=32)
    args = parser.parse_args()
    try:
        config, target = load_config(args.config)
        STATE.parent.mkdir(parents=True, mode=0o700, exist_ok=True)
        os.chmod(STATE.parent, 0o700)
        with open(STATE.parent / "observer.lock", "a") as lock:
            os.chmod(lock.name, 0o600)
            try:
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                print(json.dumps({"status": "refresh_in_progress", "retained_map": map_page(read_state(STATE), args.offset, args.limit)}))
                return
            state = read_state(STATE)
            if args.refresh:
                # UI refresh and timer share this five-minute rate limit and private lock.
                updated = state.get("updated_at")
                fingerprint = hashlib.sha256(Path(args.config).read_bytes()).hexdigest()
                if state.get("configuration_sha256") != fingerprint or not updated or (datetime.now(timezone.utc) - datetime.fromisoformat(updated)).total_seconds() >= 300:
                    state = refresh(config, target, state)
                    state["configuration_sha256"] = fingerprint
                    save_state(STATE, state)
            if state.get("updated_at"):
                state["map_age_seconds"] = max(0, round((datetime.now(timezone.utc) - datetime.fromisoformat(state["updated_at"])).total_seconds()))
            state["read_at_utc"] = now()
            print(json.dumps(map_page(state, args.offset, args.limit), ensure_ascii=False))
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as error:
        print(json.dumps({"status": "unavailable", "reason": type(error).__name__}))


if __name__ == "__main__":
    main()
