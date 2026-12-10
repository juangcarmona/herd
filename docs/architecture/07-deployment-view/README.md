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
      A1[herd-suricata UID]
      A2[herd-hawk UID]
      A3[herd-spider UID]
      A4[herd-shepherd UID]
      G[herd-control UID: UDS gateway]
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

Only temporary unprivileged test processes were launched in this work. Existing
production remains unchanged. Systemd templates prepare independent users,
read-only application/configuration, separate state, cgroups, restart limits,
protected devices/kernel and restricted networking. Landlock/seccomp launcher
adds tested filesystem restrictions and denies new socket/connect syscalls after
preconnecting the gateway. AF_UNIX filtering alone would not block Docker access.

See the [runbook](../../operations/runbook.md). Multi-UID installation, group
membership, file ownership, systemd cgroups and installed-unit connectivity must
be verified after operator approval. mTLS, containers and microVM deployment are
deferred; WireGuard peer identity is not individual workload identity.
