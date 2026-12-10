# Herd

**Observe. Reason. Protect. Act.**

A distributed infrastructure agent platform using .NET 10 and Microsoft Agent
Framework 1.28.0. Four declarative agents run through a kernel-authenticated Unix
socket gateway. Independent policy grants exact capabilities; a shared bounded
broker protects the existing local inference service. Infrastructure remains
independent of AI. Real automatic repairs are disabled.

This repository includes the extracted working Herd application and a separate
process-isolated runtime. The original deployed application remains in Local AI
Bastion during migration. [Current status](docs/operations/status.md) distinguishes
verified behavior, deployment prerequisites and deferred work.

## Build and verify

Prerequisites: Linux x86_64, .NET SDK 10.0.115, Python 3, Node 22+ for ArcShape.
Landlock ABI >= 3 and seccomp are required for isolated AgentHost runs.

```bash
npm ci --ignore-scripts --no-audit --no-fund
./run/check.sh
```

Tests use a fake OpenAI-compatible server on an ephemeral loopback port, temporary
Unix sockets, deterministic adapters and synthetic observations. They do not consume
GPU inference or mutate infrastructure. The integration suite reads a local host
snapshot through the gateway. A separate bounded real-model smoke is explicit:

```bash
python3 run/smoke_real.py
```

This uses the actual `http://127.0.0.1:12415/v1` / `qwen4-ninfer` profile, at most two
model requests, each capped at 512 output tokens. It does not change model serving.

## Run a local bounded agent

Create a private single-identity development configuration. Use a new empty directory:

```bash
python3 run/local_profile.py --agent suricata --directory /tmp/herd-dev-suricata
export HERD_RUNTIME_CONFIG=/tmp/herd-dev-suricata/runtime.json
dotnet src/Herd.ControlPlane/bin/Debug/net10.0/Herd.ControlPlane.dll
```

In another terminal, launch the restricted AgentHost:

```bash
export HERD_SOCKET=/tmp/herd-dev-suricata/gateway.sock
python3 run/isolate_agent.py \
  --state /tmp/herd-dev-suricata/agent \
  --read "$PWD/src/Herd.AgentHost/bin/Debug/net10.0" \
  -- /usr/bin/dotnet "$PWD/src/Herd.AgentHost/bin/Debug/net10.0/Herd.AgentHost.dll" \
  --agent suricata
```

Use `--validate` to initialize without inference. Stop the foreground gateway with
Ctrl+C. No public endpoint or daemon is installed. A development UID authenticates
one identity; use another dedicated UID for each concurrent production agent.
Changing `--agent` or supplying a forged HTTP header cannot change that identity.

The isolation launcher preconnects the authenticated gateway, drops inherited
operator environment/descriptors, applies Landlock and seccomp, then execs .NET.
It blocks new network connections, Docker access, policy writes and peer state
reads. Systemd adds dedicated UIDs, cgroups and protected application paths.

## Agents and migration

| Agent | Initial role | Default authority |
|---|---|---|
| Suricata | Host health, resources, services, containers | Read local observations |
| Hawk | Network inventory, discovery and topology | Read; discovery requires an additional exact target grant |
| Spider | Routes, VPN and connectivity analysis | Read and propose |
| Shepherd | Home Assistant/Zigbee observations | Read configured cached observations |

Suri, Castor and Raven remain available in the preserved compatibility application;
see [migration](docs/operations/migration.md). Owl, Beaver, Elephant and Fox are
future roles, not implemented agents.

- [Architecture and decisions](docs/architecture/README.md)
- [Discovery and source provenance](docs/discovery/current-state.md)
- [Configuration and capability reference](docs/operations/configuration.md)
- [Deployment, execution and troubleshooting](docs/operations/runbook.md)
- [Security review and threat model](docs/architecture/08-crosscutting-concepts/security.md)

The pinned `.agents/skills` catalog is retained from `juangcarmona/skills` v0.2.1.
Run `python3 run/verify_skills.py` to verify its 18 skills and 70 file hashes.
No code or workflow from the retired agent-toolkit is used.
