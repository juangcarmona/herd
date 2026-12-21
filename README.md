# Herd

**Observe. Reason. Protect. Act.**

A distributed infrastructure agent platform using .NET 10 and Microsoft Agent
Framework 1.28.0. Seven declarative agents run through a kernel-authenticated Unix
socket gateway. Independent policy grants exact capabilities; a shared bounded
broker protects the existing local inference service. Infrastructure remains
independent of AI. General automatic repairs are disabled. The opt-in
[conditional-maintenance candidate](docs/operations/conditional-maintenance.md)
adds one independently authorized generated-temporary cleanup operation; source
verification and supervised runtime qualification remain separate.

The active Bastion deployment runs seven separate agent containers and a host
gateway under Aspire from this repository. The original DevUI is stopped; its
source is retained for compatibility tests. [Current status](docs/operations/status.md) distinguishes
verified behavior, deployment prerequisites and deferred work.

[Conversations with the pack](docs/operations/pack-conversations.md) retain context across follow-ups, use Owl as the default interlocutor and let independently authorized specialists ask questions and report progress. The browser also shows household connections and explicitly confirmed read-only routines. Provider login and actual source verification remain separate steps. [Bounded Hawk–Spider investigations](docs/operations/investigations.md) remain available with their own communication and source grants.

## Active Aspire deployment

Open [Aspire](https://192.168.0.3:18888/) from the home LAN/VPN. Its application
resources are `gateway`, `suricata`, `hawk`, `spider`, `shepherd`, `cricket`,
`dolphin` and `owl`. Each agent runs in its own container and authenticated identity.

- [Talk to Owl and the pack](http://192.168.0.3:17640/)
- The unified workspace source places agents, prior requests and settings beside the conversation. [Workspace navigation and compatibility](docs/operations/pack-conversations.md) describe the candidate; deployment qualification is separate.
- [Suricata](http://192.168.0.3:17641/)
- [Hawk](http://192.168.0.3:17642/)
- [Spider](http://192.168.0.3:17643/)
- [Shepherd](http://192.168.0.3:17644/)
- [Cricket](http://192.168.0.3:17645/)
- [Dolphin](http://192.168.0.3:17646/)
- [Owl](http://192.168.0.3:17647/)

The agent console includes query history for the browser session, execution
inspection, definition editing, new animals and real per-agent tokens, latency, throughput,
queue and tool/policy events. See [console metrics and limits](docs/operations/agent-console.md).

The dashboard requires its private login link and local certificate trust. Agent
pages trust LAN clients; they have no Internet publication or per-user login.
The gateway independently authorizes every agent operation. Each query starts a
bounded assessment. Pack conversations supply explicit retained thread context;
the interface remains a shared trusted-operator workspace.

Build the image and host applications with `./run/build_containers.sh`. Qualify
four temporary containers without GPU calls using `python3 run/verify_containers.py`.
See the [container runbook](docs/operations/aspire-containers.md) for private
configuration, restart, scheduling and rollback.

The operator catalog supports named individuals sharing an animal species, editable
display names and personality, versioned starting profiles, and archive/restore for
undeployed individuals. Catalog persistence migrates to private SQLite while grants
and supervised activation remain separate.

See [operator definitions and activation](docs/operations/agent-definitions.md) for
drafts, isolation, default-deny grants and the supervised Aspire restart.

An opt-in [Telegram group sender](docs/operations/telegram-notifications.md) pairs
one private group for operator notifications. Its optional timer forwards new
daily Suricata assessments; it does not process household commands or run models.

[Cricket](docs/operations/cricket.md) is the opt-in conference scout: nightly public
CFP discovery, a scoped specialist assessment and daytime Telegram opportunities.
Its source coverage, private profile, activation and remaining limits are explicit.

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
| Shepherd | Home Assistant/Zigbee observations | Read cached observations or explicitly authorized Home Assistant sensors |
| Cricket | Conference and CFP discovery | Read approved public sources |
| Dolphin | Prepare a source-linked newsletter | Read approved sources; publication requires its separate explicit authority |
| Owl | Default interlocutor and specialist coordination | Consult only independently authorized recipients; no inherited household authority |
| Castor | Conditional generated-temporary maintenance candidate | Fixed planning/cleanup operations only with exact independent grants and private operator policy |

The original Suri, Castor and Raven remain in the stopped compatibility application;
see [migration](docs/operations/migration.md). Shepherd also has typed Home Assistant
sensor tools and a required native skill; live reads need exact policy, a configured
sensor scope and actual provider authorization. The new isolated Castor candidate
is separate from its compatibility namesake; it performs no model-driven deletion.
Elephant and Fox remain future roles.

- [Architecture and decisions](docs/architecture/README.md)
- [Discovery and source provenance](docs/discovery/current-state.md)
- [Configuration and capability reference](docs/operations/configuration.md)
- [Deployment, execution and troubleshooting](docs/operations/runbook.md)
- [Security review and threat model](docs/architecture/08-crosscutting-concepts/security.md)

The pinned `.agents/skills` catalog is retained from `juangcarmona/skills` v0.2.1.
Run `python3 run/verify_skills.py` to verify its 18 skills and 70 file hashes.
No code or workflow from the retired agent-toolkit is used.

## Living product foundation

The local engineering candidate adopts Lighthouse and retains the existing runtime.
See [authority adoption and evidence](docs/engineering/adoption.md), the
[proposed roadmap](docs/engineering/roadmap.md) and the
[required product decisions](docs/engineering/product-review.md). The owner-approved initial ProductShape baseline is applied locally, with
canonical citations. The approved pack conversation scope is implemented; the
broader collaborative-Herd proposal retains its own product decisions. The complete
verification gate checks product citations, authority ownership, source secrets
and the non-destructive runtime suite. See the recorded product decisions before
expanding the prototype or operational scope.

The optional [Dolphin AI newsletter](docs/operations/dolphin.md) prepares source-linked
Spanish editions and supports explicit publication to its bound Telegram channel.
Its first slice has no activated unattended publication schedule.

[Shepherd's delegated DomusMind agenda connector](docs/operations/shepherd-domusmind.md)
is an opt-in implementation. Its private enrollment and read-only
activation remain blocked on the documented product and operational prerequisites.

## Module identity

The [Herd brand kit](ui/brand/README.md) includes the friendly H logo, light/dark
and compact variants, PNG exports, a preview with the existing animals, and the
[implementation handoff](docs/design/herd-brand.md).
