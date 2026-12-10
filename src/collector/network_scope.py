"""Shared private-LAN target and connected-route validation."""

import ipaddress
import json
import re
import subprocess

PRIVATE_NETWORKS = tuple(ipaddress.ip_network(cidr) for cidr in ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16"))
IDENTIFIER = re.compile(r"[a-z][a-z0-9-]{0,62}\Z")
INTERFACE = re.compile(r"[a-zA-Z0-9][a-zA-Z0-9_.:-]{0,14}\Z")


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate configuration field")
        result[key] = value
    return result


def validate_target(target):
    if not isinstance(target, dict) or set(target) != {"id", "cidr", "interface"}:
        raise ValueError("Only id, cidr and interface are accepted")
    if not all(isinstance(value, str) for value in target.values()):
        raise ValueError("Discovery target values must be strings")
    if not IDENTIFIER.fullmatch(target["id"]) or not INTERFACE.fullmatch(target["interface"]):
        raise ValueError("Invalid target identifier or interface")
    network = ipaddress.IPv4Network(target["cidr"], strict=True)
    if network.prefixlen < 24 or not any(network.subnet_of(private) for private in PRIVATE_NETWORKS):
        raise ValueError("Discovery requires a private IPv4 subnet of at most 256 addresses")
    return network


def connected_source(target):
    result = subprocess.run(["ip", "-j", "route", "show", "dev", target["interface"]],
                            capture_output=True, text=True, timeout=5, check=True)
    if len(result.stdout) > 262144:
        raise ValueError("Oversized route output")
    routes = json.loads(result.stdout)
    if not isinstance(routes, list) or not all(isinstance(route, dict) for route in routes):
        raise ValueError("Invalid route output")
    network = ipaddress.IPv4Network(target["cidr"])
    for route in routes:
        if route.get("scope") != "link" or route.get("gateway") or "linkdown" in route.get("flags", []):
            continue
        try:
            connected = ipaddress.IPv4Network(route.get("dst", ""))
            source = ipaddress.IPv4Address(route.get("prefsrc", ""))
        except ValueError:
            continue
        if network.subnet_of(connected) and source in connected:
            return str(source)
    raise ValueError("Target is not on the configured directly connected interface; routed/VPN targets need separate authorization")
