---
title: Node observer contract proposal
description: Proposed first read contract for issue 42 across four infrastructure nodes.
---

# Node observer contract proposal

**Status: proposed.** On 2026-12-17, the owner selected a small Rust observer as
the experimental implementation candidate. This records a proposal and a
technology selection for an experiment; it does not accept an ADR, apply a
Product Change, implement distributed transport or authorize installation on
any node. The four nodes in scope are Bastion, NodeHome, Almorox and EdgeHub.

## Responsibilities and scope

- **Node observer:** one unprivileged Rust process on each node collects host OS
  metrics and a selected, fixed inventory of container, systemd-service and
  process lifecycle state from that node. It has no model, shell, arbitrary URL
  fetch, Docker socket or root grant. Its evidence is untrusted data. Later
  fixed, bounded operations are a separate future scope.
- **Herd on Bastion:** owns agents, grants and observations. Its existing HA
  connector configuration maps each node to its own connection and supports
  several configured instances; current capabilities are read-only.
  Herd derives the requesting agent from the existing authenticated local
  context, applies Herd's own grants, and records the result. A node certificate
  identifies a node; it does not identify an agent.
- **Node-local policy:** independently limits which selected inventory the
  observer may read on its own node. A remote read requires both Herd's exact
  grant and the node's local grant. Neither side creates the other's grant.
- **Source systems:** remain authoritative for their own state. The observer
  reports runtime lifecycle only; it is not a SonarQube API adapter. SonarQube
  project-quality results belong to Lighthouse and Lighthouse Control Center.

Inventory must distinguish a service, its concrete instance, the runtime that
hosts it, and the node that runs that runtime. In particular, Lighthouse Control
Center production and development instances are separate inventory entries.
NInfer runtime placement is unknown until directly observed; do not infer it
from an old benchmark fixture or configuration mention. A SonarQube container's
generic lifecycle may be inventoried without claiming project quality status.

## First read contract

The first slice is limited to host metrics and selected local inventory. It
reports typed values such as CPU, memory, disk and uptime samples, plus lifecycle
state for explicitly selected containers, systemd units and processes. It does
not include project-quality APIs, arbitrary process arguments or logs, command
execution, or repair. The selection and field allowlist are configured by the
node owner; absence or access denial produces unknown/unavailable evidence,
never an inferred healthy state.

Use versioned, strict JSON over an outbound node-initiated HTTPS connection with
mTLS. No inbound node listener is required. Reject unknown fields, duplicate
JSON keys, unsupported schema versions, malformed IDs, oversized bodies and
expired messages. Because schemas are strict, a changed field set requires an
explicitly supported version. Keep current `EdgeRegistration`, `EdgeBatch`,
`EdgeCommand` and `Observation` names where applicable.

Each request binds a request ID, execution/correlation IDs, idempotency key,
node, typed capability, selected resource, exact content digest and short
deadline. Herd derives the originating agent from its authenticated request;
the node cannot choose or impersonate an agent. The result echoes the bindings
and carries a typed value, decision, completion time, source timestamp and
freshness interval. Herd accepts it only when every binding matches and stores
an observation with source, node, resource, observation type, provenance and
freshness. These are proposed fields, not accepted API contracts or invented
capability identifiers.

Registration advertises only the intersection of locally configured reads and
centrally granted exact tuples. A heartbeat reports observer reachability and
certificate status only; it never refreshes sample freshness. Consumers mark a
sample stale or unknown when its own freshness interval expires, even if
heartbeats continue.

## Identity, authorization and failure behavior

Enrollment binds an approved node ID to a short-lived client certificate.
Renewal, revocation authority and service availability remain open decisions.
WireGuard/private-LAN membership is network reachability, not node identity.
Central grants and node-local grants both apply to each request. Preserve strict
schema validation, the central grant, local grant and own-node certificate
identity checks at every admission.

Requests and local collection have short configured deadlines. Set concrete
values from measurement before implementation; the existing five-second local
health sample is evidence for its own path, not a remote budget. Cancellation
stops waiting/admission but does not prove a running read stopped. A stale or
unreachable authorization/revocation view fails closed and status is unknown.

Every replay rechecks current central and local authorization, certificate
status and request expiry before returning a receipt. A same-key, same-digest
replay may return the original receipt and sample timestamp/freshness only; it
must not refresh evidence or disclose cached sample data after revocation. A
same key with different content is denied as a conflict. An indeterminate
execution is not automatically retried. Preserve bounded offline retention.
The existing registry saturates at 8,192 remembered batch IDs. Before continuous
collection, define and implement a bounded retention/rotation and replay window
that supports valid retries across restart. Surface saturation; never silently
evict replay state in a way that re-enables duplicate execution.

## Representative paths

**Successful read:** Suricata requests a selected lifecycle read. Herd resolves
Suricata from its local authenticated context and checks its manifest and exact
grant. Herd authenticates the client certificate as the exact enrolled node and
sends the request over the session initiated by that node. The observer validates
the trusted Herd endpoint, the request's own-node binding and its local grant.
This transport is proposed and not implemented. It reads only the selected
host/container/systemd/process data and
returns matching bindings. Herd checks the bindings and current authorization,
then persists the receipt and provenance-bound observation. A lifecycle result
does not imply project-quality status.

**Rejected:** a request includes an arbitrary URL or command, another node's
resource, an agent identity, unsupported version, expired deadline, or changed
content under a reused idempotency key. Strict validation or either grant
rejects it before collection; audit retains IDs and decision metadata, not
credentials or raw prompts.

**Uncertain:** the connection drops after collection but before Herd receives
the result. Herd records the request as indeterminate and does not retry it
automatically. Operators see unknown/stale until a later newly admitted sample
arrives. A heartbeat cannot resolve the sample.

## Ownership and evolution

Herd owns agents, grants and observations. Each node owner controls its local
inventory selection and grants. Private LAN/VPN routes must be verified for each
node; the remote observer transport remains proposed. This adds
no generic proxy, broker, microfrontend or platform. DomusMind household use
is a separate proposed integration: its backend would use its own credentials
and person/house/entity/action policy to access the private Home Assistant APIs.
That integration is not implemented here. Ordinary household views must remain
independent of Herd or Bastion LLM availability.

The initial experiment should collect host metrics and one selected lifecycle
inventory on Bastion using synthetic fixtures, then evaluate resource limits,
schema validation, identity binding, deadlines, freshness, replay and bounded
offline retention. Only after independent review and a separate authorization
should a single remote node be enrolled; expansion to NodeHome, Almorox and
EdgeHub requires its own node-owner authorization and qualification. Do not
introduce fixed operations until their exact purpose and authority are separately
designed.

The [runtime evaluation](../07-deployment-view/node-observer-runtime-evaluation.md)
contains a historical minimal-prototype comparison. Its Sonar-shaped loopback
fixture measured only a device-level HTTP exchange; it is not the product target
or evidence for a SonarQube adapter. The comparison remains useful only within
its recorded fixture scope.

## Evidence and implementation boundary

- [Current edge types](../../../src/Herd.Contracts/Contracts.cs) and
  [local command guard](../../../src/Herd.Core/EdgeCommands.cs).
- [Current registry, replay and capacity bounds](../../../src/Herd.Core/EdgeRegistry.cs)
  and [edge runtime loop](../../../src/Herd.EdgeRuntime/Program.cs).
- [Gateway request authorization and idempotency](../../../src/Herd.Core/Gateway.cs),
  [local transport/kernel identity](../../../src/Herd.Core/Transport.cs), and
  [ControlPlane principal resolution and edge routes](../../../src/Herd.ControlPlane/Program.cs).
- [Section 05](README.md), [Section 08 security](../08-crosscutting-concepts/security.md),
  [ADR 005](../09-architecture-decisions/005-edge-runtime.md),
  [Section 06 runtime](../06-runtime-view/README.md), and
  [Section 07 deployment](../07-deployment-view/README.md).
- [Existing read-only Home Assistant connector](shepherd-home-assistant-reads.md).

Current code supports local deterministic reads, kernel-derived local
principals, registered edge identities, own-node observed data, bounded batches,
replay rejection and freshness metadata. It does **not** implement remote mTLS,
certificate enrollment/renewal/revocation, typed remote command/result transport,
dual-ended grants or the proposed observer inventory contract.
