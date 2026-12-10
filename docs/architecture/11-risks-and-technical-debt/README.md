---
title: Risks and technical debt
arc42-section: "11"
description: Known risks, technical debt, and their planned responses.
---

# Risks and technical debt

- Active Docker containers use distinct numeric UIDs and verified cgroup limits.
  Dedicated host-account templates are not installed. Rootless user namespace
  mapping is unavailable; Docker userns-remap must not silently change peer IDs.
- Legacy trusted-operator DevUI is stopped; compatibility source remains for tests.
- Landlock ABI 8 does not mediate pathname Unix socket connect. Containers expose
  only the authenticated gateway, with no Docker/admin socket. The separate host
  launcher preconnects that gateway and blocks new socket/connect calls. Neither
  design may rely solely on AF_UNIX filtering. Children inherit restrictions.
- Containers and Linux launchers are defense in depth, not a VM boundary. Host
  administrators and the trusted Docker/operator account remain authoritative.
- Gateway/adapters are trusted code. They share one process in this initial small
  architecture. A compromised gateway is inside the authorization trust boundary.
- NInfer remains shared with other applications. Herd's concurrency-one limit
  does not bound their demand or prove GPU-wide exclusivity. The old application
  is stopped; the migrated daily assessment now uses the bounded gateway.
- Timeout/cancellation does not prove upstream inference quiescence. Quarantine
  requires operator verification before clearing; it is not an automatic retry.
- Cache observations can be stale; registry presence is not liveness, a route is
  not a peer handshake and a successful probe is not overall system health.
- HA uses an existing sanitized household cache, not a newly authenticated HA API
  client. Live multi-site HA and WireGuard peer-stat integrations require review.
- Edge process contracts work locally. Distributed HTTPS/mTLS, certificate mapping,
  remote command transport and remote deployment are deferred.
- Global serial capability dispatch favors a simple security boundary; long probes
  can delay other reads. Split bounded adapter workers when evidence warrants it.
- Replay/batch stores cap at 8,192; operator rotation is required. No silent expiry
  of action receipts or claims of exactly-once execution across crashes.
- Typed contracts cover broad inventory kinds; full lifecycle CRUD and semantic
  long-term memory are deferred. No graph database is needed for current evidence.
