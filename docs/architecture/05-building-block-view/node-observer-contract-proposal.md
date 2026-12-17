---
title: Node observer contract proposal
description: Proposed bounded remote observer and read protocol for issue 42.
---

# Node observer contract proposal

**Status: proposed.** This note describes a contract for deterministic Linux
observers on Bastion, NodeHome, Almorox and EdgeHub. It does not claim distributed
transport, certificate enrollment, production adapters, ProductShape approval
or deployment. ADR 005 accepts local edge contracts and explicitly defers
distributed HTTPS/mTLS. Existing types and names below describe current source;
italicized `proposed` fields and terms are additions requiring review.

## Responsibilities and scope

- **Local observer:** a small, unprivileged process samples only a fixed catalogue
  of typed read adapters on its own node. It has no model, shell, script runner,
  arbitrary URL fetch, Docker socket or root grant. Its evidence is untrusted data.
- **Herd ControlPlane:** authenticates the enrolled node certificate, maps it to
  exactly one registered node principal, enforces central grants, validates
  envelopes and deadlines, deduplicates requests, and stores bounded receipts and
  observations. The certificate identifies a node, never an originating agent.
- **Node-local policy:** independently grants exact adapter/capability, node and
  resource tuples. A request runs only when both the central grant and local grant
  authorize it. Central revocation stops future admissions; local revocation
  stops local execution. Neither side can create the other's grant.
- **Originating agent:** remains the existing kernel-authenticated local Herd
  principal. It asks Herd for a typed read; Herd binds its authenticated principal
  and execution to the remote request. A node cannot supply, choose or impersonate
  an `originAgent` value. The local kernel principal and SO_PEERCRED mapping remain
  unchanged.

The factory catalogue may describe Lighthouse Control Center, runners,
SonarQube with PostgreSQL, inference/LiteLLM, and shared identity/DNS as services
and dependencies. This is inventory scope, not a promise to implement every
adapter. The proposed `service.health.read` capability uses SonarQube as its first
read example; it is not an existing or accepted capability. Report service runtime
state and quality-gate result as separate observations; a running service does not mean a
gate passed. Report runner connectivity (`online`) separately from job admission
or successful job execution. Those source authorities remain authoritative.

## Proposed protocol

Use versioned, strict JSON over an outbound node-initiated HTTPS connection with
mTLS. No inbound listener is required on a node. Reject unknown fields, duplicate
JSON keys, unsupported schema versions, malformed IDs, oversized bodies and
expired messages. Because strict schemas reject unknown fields, every field-set
change requires an explicitly supported schema version; negotiate the exact
supported version/features during registration. Do not assume optional fields are
compatible within a version; incompatible field changes require a version bump.
Keep current `EdgeRegistration`, `EdgeBatch`, `EdgeCommand` and `Observation` names
where applicable.

Proposed request envelope:

```json
{
  "protocolVersion": "1.0",
  "requestId": "opaque-id",
  "executionId": "herd-run-id",
  "correlationId": "opaque-id",
  "idempotencyKey": "opaque-id",
  "node": "sonarqube-node",
  "capability": "service.health.read",
  "resource": "sonarqube",
  "arguments": {},
  "deadline": "UTC timestamp"
}
```

Herd derives origin agent from its authenticated local request context and binds
it, the certificate node identity, request ID, exact content digest and execution
ID into the durable receipt. Proposed result envelope echoes protocol version,
request ID, execution ID, correlation ID, node, capability, resource and digest;
includes decision, code, completion time and typed evidence/result; and is accepted
only when every binding matches. `Observation` retains source, node, resource,
type, timestamp, freshness, `Observed` evidence kind and provenance. Adapters
return structured values; they never return commands for another process to run.

Registration advertises only the intersection of local configured capabilities
and centrally granted exact tuples. Heartbeat reports process reachability and
certificate status only. A successful heartbeat does not refresh observation
freshness. Samples carry their own source time and freshness interval; consumers
must report stale/unknown after that interval even while heartbeats continue.

## Identity, authorization and failure behavior

Enrollment binds a centrally approved node ID to a short-lived client certificate
and pinned trust chain. Renewal proves possession of the existing key or completes
a separately approved re-enrollment; revocation blocks new TLS sessions and
in-flight admissions. Exact enrollment, renewal, revocation authority and service
availability are open decisions. Do not equate WireGuard membership with node
identity. Cert revocation is enforced at the next handshake/admission check;
already-running local reads may finish only within their short deadline. If the
revocation feed is stale or unreachable, central admission fails closed and status
is **unknown**, never healthy by assumption.

The current EdgeRuntime gives its local health sample a 5-second deadline. This is
source evidence for that local path, not a remote service budget. Set remote request
and end-to-end deadlines from measured, configured limits before implementation.
Cancellation stops waiting/admission and is recorded, but is not proof of undo or
of stopping an already-started read. Do not automatically retry after an
indeterminate execution. Every replay rechecks current central and local
authorization, certificate revocation state and request expiry before returning a
receipt. A same-key, same-digest replay may return only the original receipt and
sample timestamp/freshness; it must not refresh stale evidence or return cached
sample data after a grant is revoked. Same key with different content is a conflict
and is denied. A new key requires a new admission and grant check. Expired requests
are rejected before execution.

Retain only bounded metadata, typed result data and the minimum replay state needed
for the documented deduplication window. Existing edge ingestion limits are 32
observations per batch, 1,024 current observations and 8,192 remembered batch IDs;
at batch saturation ingestion rejects and requires operator rotation. The current
edge registration/heartbeat/observation state is JSON-backed and has no distributed
certificate lifecycle. A production design must set retention/rotation policy,
surface saturation and avoid silent eviction that re-enables duplicate execution.

## Example paths

**Successful read:** Suricata asks Herd for a SonarQube health read. Herd resolves
Suricata from its local kernel UID, checks its manifest and central exact grant,
then sends a bounded typed request over the node-initiated outbound mTLS
session. The SonarQube node checks its independent local grant and samples a fixed
read adapter. The result returns with matching bindings; Herd persists the receipt
and provenance-bound observation. The report can say “service up” while the
quality gate remains separately “unknown” until its own authorized read completes.

**Rejected:** a node submits an arbitrary URL, shell text, another node/resource,
an agent identity, unsupported version or changed-content duplicate. Strict
validation or either grant denies it before adapter execution; audit records IDs
and decision metadata, not secrets or raw prompts.

**Uncertain:** connection drops after local execution but before result receipt.
Herd records the request indeterminate and does not replay it automatically. The
operator sees unknown/stale until a later fresh sample or explicit resolution.
Heartbeat alone cannot resolve the sample. Cancellation does not roll back a read
or establish that work stopped.

## Evolution and decisions

This proposal adds a product capability for cross-node observation and identity,
credential lifecycle, trust-boundary and freshness semantics. Update ProductShape
only through a reviewed Product Change with real citations; no product IDs,
digests or approval are asserted here. Record consequential protocol, identity,
retention and revocation choices as accepted ADR changes before implementation.
Preserve ADR 005's local own-node read and no-mutation boundary until those decisions
are accepted.

Pilot in stages: (1) contract/schema and threat review, (2) Bastion loopback/synthetic
TLS fixture with one read-only SonarQube adapter, (3) one explicitly authorized
node and certificate lifecycle rehearsal, (4) independent review and observed
freshness/revocation/restart qualification, (5) separately authorized expansion to
NodeHome, Almorox and EdgeHub. Herd owns identity-to-agent binding, grants, receipts
and observations; each node owner controls local grants and adapter access;
Lighthouse Control Center, runner, SonarQube/PostgreSQL and inference operators own
their source-of-truth status; shared identity/DNS operators own those services.
The owner selected Rust for the next isolated observer prototype on 2026-12-17.
The [local Rust experiment](../../../run/prototypes/node-observer/README.md)
implements bounded host and optional loopback SonarQube reads only. This selection
does not accept the distributed protocol or replace the .NET EdgeRuntime. The
[runtime evaluation](../07-deployment-view/node-observer-runtime-evaluation.md)
records the prototype comparison and its limits; it does not qualify this protocol.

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

Current code supports local deterministic reads, kernel-derived local principals,
registered edge identities, own-node observed data, bounded batches, replay
rejection and freshness metadata. It does **not** implement remote mTLS,
certificate enrollment/renewal/revocation, typed remote command/result transport,
dual-ended grants or the service catalogue adapters described above.
