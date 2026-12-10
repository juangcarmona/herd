#!/usr/bin/env python3
"""Prepare, never remotely install, a dedicated forced-command LAN observer grant."""

import argparse
import base64
import copy
import json
import os
from pathlib import Path
import shlex
import subprocess
import sys
import zlib

COLLECTORS = Path(__file__).resolve().parents[1] / "src/collector"
sys.path.insert(0, str(COLLECTORS))
from house_observer import load_config
from lan_observer import validate_grant


def forced_command(grant):
    validate_grant(grant)
    bundle = {"grant": grant, "discovery": (COLLECTORS / "network_scope.py").read_text(),
              "observer": (COLLECTORS / "lan_observer.py").read_text()}
    encoded = base64.b64encode(zlib.compress(json.dumps(bundle).encode(), 9)).decode()
    program = ("import sys,types,zlib,base64,json;"
               "b=json.loads(zlib.decompress(base64.b64decode('" + encoded + "')));"
               "m=types.ModuleType('network_scope');exec(b['discovery'],m.__dict__);"
               "sys.modules['network_scope']=m;sys.argv=['herd-lan-observer',json.dumps(b['grant'])];"
               "exec(b['observer'],{'__name__':'__main__'})")
    return "/usr/bin/nice -n 10 /usr/bin/python3 -c " + shlex.quote(program), bundle


def authorization(command, public_key):
    if not public_key.startswith("ssh-ed25519 ") or "\n" in public_key:
        raise ValueError("Expected one Ed25519 public key")
    line = 'restrict,command="' + command.replace("\\", "\\\\").replace('"', '\\"') + '" ' + public_key
    if len(line.encode()) >= 8192:
        raise ValueError("Forced observer exceeds OpenSSH authorized-key line limit")
    return line


def enrollment_command(profile, grant, authorized):
    preflight = ("import socket;assert socket.gethostname().casefold()==" + repr(grant["hostname"].casefold()) +
                 ";s=socket.socket(socket.AF_INET,socket.SOCK_DGRAM,socket.IPPROTO_ICMP);s.close()")
    remote = ('set -eu; /usr/bin/python3 -c ' + shlex.quote(preflight) +
              '; umask 077; mkdir -p "$HOME/.ssh"; chmod 700 "$HOME/.ssh"; '
              'touch "$HOME/.ssh/authorized_keys"; chmod 600 "$HOME/.ssh/authorized_keys"; '
              'herd_observer_key=' + shlex.quote(authorized) + '; '
              'grep -qxF -- "$herd_observer_key" "$HOME/.ssh/authorized_keys" || '
              'printf "\\n%s\\n" "$herd_observer_key" >> "$HOME/.ssh/authorized_keys"')
    return "ssh " + shlex.quote(profile["user"] + "@" + profile["address"]) + " " + shlex.quote(remote)


def prepare(config_path, profile_id, grant, output):
    config, _ = load_config(config_path)
    profile = next(p for p in config["remotes"] if p["id"] == profile_id)
    if profile["hostname"] != grant["hostname"]:
        raise ValueError("Grant hostname does not match configured observer")
    if not output.is_absolute():
        raise ValueError("Private output directory must be absolute")
    output.mkdir(parents=True, mode=0o700, exist_ok=True)
    os.chmod(output, 0o700)
    command, bundle = forced_command(grant)
    key = output / "observer_key"
    if not key.exists():
        subprocess.run(["ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-C", "herd-active-observer-" + profile_id, "-f", str(key)], check=True)
    os.chmod(key, 0o600)
    authorized = authorization(command, key.with_suffix(".pub").read_text().strip())
    candidate = copy.deepcopy(config)
    staged = next(p for p in candidate["remotes"] if p["id"] == profile_id)
    staged.update(identity_file=str(key), active_target=grant["target"])
    artifacts = {
        "observer.authorized-key.pub": authorized + "\n",
        "observer-source.json": json.dumps(bundle, indent=2),
        "network-observers.candidate.json": json.dumps(candidate, indent=2),
        "enable-active-observer.sh": "# Run the following single command from your authenticated hub session.\n" + enrollment_command(profile, grant, authorized) + "\n",
        "README.txt": "Prepared only; live observer configuration has not been changed.\nThe installer checks hostname and unprivileged ICMP support, then appends one dedicated restricted public key.\nThe key runs only a pinned LAN collector with nice 10, 96 MiB address-space and 5 CPU-second limits.\nNo service, model, package, privileged account, port scan, interactive shell or forwarding is installed.\nLocal metadata state enforces a five-minute cooldown and a fifteen-minute full-LAN cadence, even across SSH calls.\nAfter enrollment, verify the candidate profile, resource metrics, target scope and forwarding denial before adopting candidate configuration.\nRemove only the dedicated herd-active-observer key row to revoke it; existing passive access is preserved.\n",
    }
    for name, content in artifacts.items():
        path = output / name
        path.write_text(content)
        path.chmod(0o600)
    subprocess.run(["bash", "-n", str(output / "enable-active-observer.sh")], check=True)
    load_config(output / "network-observers.candidate.json")
    print(json.dumps({"status": "prepared_not_installed", "directory": str(output), "authorization_bytes": len(authorized.encode())}))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", required=True)
    parser.add_argument("--profile", required=True)
    parser.add_argument("--grant", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    os.umask(0o077)
    prepare(args.config, args.profile, json.loads(Path(args.grant).read_text()), Path(args.output))
