---
title: Deployment view
arc42-section: "07"
description: Infrastructure and environment mapping for the system.
---

# Deployment

```mermaid
flowchart TB
  subgraph Home[HOME LAN]
    subgraph B[Bastion]
      A1[Suricata container: UID 62001]
      A2[Hawk container: UID 62002]
      A3[Spider container: UID 62003]
      A4[Shepherd container: UID 62004]
      G[Host gateway: operator UID]
      N[Existing NInfer service]
      A1 & A2 & A3 & A4 -->|UDS only| G
      G -->|Loopback configured API| N
    end
    NH[Node Home: existing HA and observers]
  end
  E[EdgeHub: existing VPN hub]
  AL[Node Almorox: existing lightweight observer]
  NH --- E
  E --- AL
  G -.->|Future authenticated edge runtime| NH
  G -.->|Future authenticated edge runtime| AL
```

The active Bastion deployment uses four Docker containers orchestrated by Aspire,
with numeric UIDs 62001–62004 and distinct named state volumes. Each container has
one CPU, 768 MiB RAM/swap, 128 PIDs, a read-only root filesystem, no Linux
capabilities and `no-new-privileges`. It mounts only its state and the gateway
socket directory. It has no Docker socket, host credentials or inference URL/key.

The trusted gateway runs on the host as the operator account to reuse existing
deterministic collectors and private sanitized observation sources. Linux
SO_PEERCRED authenticates container UIDs without user namespace remapping. The
operator UID is a separate health-only principal; policy files remain outside all
containers. Agent HTTP listeners are published only on Bastion's private LAN IP.
Landlock denies outbound TCP and filesystem escape; seccomp denies UDP and other
socket families. Unix connections work only to exposed container-local sockets.

The old DevUI is stopped. The five-minute deterministic observer and daily
Suricata assessment now execute source from this repository. The latter uses the
bounded agent API instead of calling inference directly. Inference service
configuration/PID and remote observer installations were not changed.

See the [container runbook](../../operations/aspire-containers.md) and
[ADR 007](../09-architecture-decisions/007-aspire-containers.md). Systemd templates
for dedicated host accounts are an alternative, not the active deployment.
An isolated distributed mTLS source experiment is described in
[ADR 013](../09-architecture-decisions/013-readonly-node-gateway.md).
Real distributed enrollment and new edge-runtime installations remain deferred.

The optional trusted-LAN operator console binds port 17640 on the host gateway.
New catalog-defined animals add isolated Aspire containers with reserved UIDs
62100–62115 and distinct volumes/ports. Activating a saved definition restarts
Herd after active work finishes; NInfer and remote observers are unchanged.
See [operator definitions](../../operations/agent-definitions.md).

[Node observer runtime evaluation](node-observer-runtime-evaluation.md) records
the bounded Rust/.NET comparison for issue #42. Its measurements concern a local
prototype; production transport, packaging and host enrollment remain separate.

## Proposed family document service

DomusMind on Node Home connects directly over mutual TLS to a dedicated Herd
instance on Bastion at `192.168.0.3:17651`. The proposed runtime sets
`documentAnswers.allowPrivateNetwork` to `true` and binds that specific private
IPv4 address. The private pilot remains on its loopback profile. Give the new
instance its own protected configuration, state, telemetry identity and
production CA, server leaf and DomusMind client leaf. DomusMind verifies the
server IP SAN. Herd requires the admitted client leaf and the exact household,
audience and purpose grant from the [document-answer runtime](../06-runtime-view/document-evidence-answers.md).

The operator limits ingress to the intended private path from Node Home and
verifies both TLS and reachability before enabling consumer traffic. Offline
validation checks the listener settings and certificate chain. A connected
deployment check still needs the actual server IP, client trust and LAN route.
