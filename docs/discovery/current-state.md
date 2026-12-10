# Discovery — 2026-12-10

## Evidence and product boundaries

Herd source is the dirty `feat/herd-network-foundation` worktree of Local AI Bastion,
based on commit `4f3c3c58291744752995ac496ca38c425a7f2e32`. The extraction manifest
records SHA-256 of selected working files, including uncommitted changes. Nothing
was removed from the original worktree. Source files, tests, example configuration,
collectors and the pinned skills catalog were copied. Build outputs, private launch
settings, credentials, SSH material, telemetry certificates and state were excluded.

The requested `juangcarmona/herz` remote returned 404 and the requested directory
was absent. A different clean `juangcarmona/herd` checkout exists (repository ID
1491140602, initial commit 36a09dc1f1cc82134334f4d3e237f51ea38e0180). It was
preserved. This working directory was initialized locally without a remote pending
owner clarification. The owner subsequently confirmed Herd is correct; Herz was a transcription error. The extraction commit was applied onto the existing Herd history without altering its initial commit.

## Existing software and behavior

- .NET SDK 10.0.115, runtime 10.0.15; Linux x64.
- `src/Suricata`: ASP.NET Core, Microsoft Agent Framework OpenAI/Workflows 1.28.0;
  DevUI 1.28.0-preview.261106.1; OpenTelemetry 1.21.0.
- `src/AppHost`: Aspire 17.0.0 orchestration. `src/Herd.Tests`: console assertions.
- Suri: system snapshots and health diagnosis; Castor: read-only follow-up and
  proposals; Hawk: network snapshots, scoped discovery and maintained household
  map; Raven: network information without refresh. `/inspect` runs Suri→Castor;
  `/devui`, `/v1/responses`, `/v1/entities` expose interactive compatibility APIs.
- Instructions and tools: `Suricata/Program.cs` and `Suricata/HerdContext.cs`.
  MAF function invocation has six iterations, output 1,000 tokens (Hawk 2,500).
- Python collectors use fixed argument lists, bounded subprocesses and read-only
  probes. There is no general shell tool. Discovery covers authorized connected
  private /24 networks only. SSH observers have forced commands and pinned keys.
- House map: bounded atomic JSON with locks, provenance, source coverage, first
  seen/last positive observations, change history and explicit unknown state.
- Skills: 18 skills / 70 files from juangcarmona/skills v0.2.1, commit
  a759761f1ce17328a7b46e1836cfe2cec3510365; lock retains license and file hashes.

## Inference verified live

The production server is standalone NInfer, not a current llama.cpp endpoint.
`http://127.0.0.1:12415/health` and `/v1/models` returned 200. Actual Chat
Completions base URL is `http://127.0.0.1:12415/v1`; model ID is `qwen4-ninfer`.
Health version is `2026-12-06.4+a7482e7`. The local API is unauthenticated on
loopback; the old OpenAI client supplies a non-secret dummy `local` key. Profiles
support an environment variable reference for future real authentication.

Server configuration: Qwen4 35B A3B Q4_K_M mixed quantization; context 131072,
concurrency 3, pending 3, MTP draft 2, high reasoning, vision enabled, int8 KV.
Chat template is the Qwen4 model resource `chat_template.jinja`. Existing tool
calling uses OpenAI chat function schemas through `IChatClient` and MAF. No model,
template, server configuration or active service is changed by this extraction.
Server-internal FIFO admission covers NInfer clients; it is not an authenticated
Herd-wide concurrency-one contract. Herd therefore needs its own shared broker.

## Runtime, access and actual topology

Production `bastion-aspire-lan.service` and `bastion-ai-qwen4-ninfer.service` remain
active. Herd UI is LAN-bound at `192.168.0.3:17632`; Aspire dashboard is separate.
`bastion-sentinel.timer` runs the deterministic snapshot/daily analysis workflow;
`herd-network-watch.timer` maintains read-only observations every five minutes.
Private configuration and state are under the operator's `~/.config/herd` and
sentinel data directory. They are not repository assets.

Bastion and Node Home belong to the same HOME LAN, 192.168.0.0/24. Bastion is
192.168.0.3, Node Home .2. Node Home terminates WireGuard at 10.10.0.20 and routes
the remote 192.168.1.0/24 LAN. Node Almorox is 192.168.1.2 with WireGuard
10.10.0.10. Hub address 10.10.0.1 is reachable, but an automated management profile
for EdgeHub is unverified. Routes do not prove all VPN peers healthy.

Node Home has existing Home Assistant, Zigbee2MQTT and Mosquitto integrations.
The existing restricted observer projects selected registry/sensor data without
reading HA credentials. Node Almorox has passive metadata plus a separately granted
lightweight ICMP observer: five-minute known-host checks and a fifteen-minute full
/24 check. It uses no LLM or installed long-running daemon. Home Assistant/Zigbee
on Almorox are declared by the requested target topology, not verified here.
A replaced router leaves stale HA registry identity: do not equate declarations
with current observed MAC addresses or infer device type from an open port alone.

## Risks and decoupling

The legacy process runs as the interactive operator, who belongs to sudo/docker
and other groups. Its application-level role checks do not isolate compromised
agents. DevUI is trusted-operator functionality, not a hardened public API. The
legacy executable is retained for compatibility, never the isolated security path.
Collectors locate files relative to the build tree; compatibility commands must
retain that layout. New adapters must own absolute configured collector paths.
There are no shared per-agent execution budgets or independent agent identities
in the legacy application. Remote SSH/HA credentials must remain outside agents.

Unprivileged user namespace mapping fails on this host (`uid_map: Operation not
permitted`). Dedicated production identities and system services require operator
installation. Templates and policy tests cannot alone certify those OS boundaries.
No remote runtime deployment or infrastructure mutation is authorized in this task.
