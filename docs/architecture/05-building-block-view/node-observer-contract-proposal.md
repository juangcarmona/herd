---
title: Read-only node gateway contract
description: Approved Node Home scope and isolated source experiment for issue 42.
---

# Read-only node gateway contract

**Status: product scope approved and applied in this branch; source experiment
under qualification.** The owner approved Node Home as the first target on
2026-12-17 and authorized ProductShape application and continued implementation.
Human merge accepts the resulting baseline. Real node installation, live grants,
continuous polling and operations remain separate gates.

<!-- pdac:cite id="UC-NODE-RUNTIME-OBSERVATIONS" digest="sha256:55ad4204651c724a7c77acffade216a4da75c7a2ff8e2dca1f1b6b027a60a2dc" -->

## Responsibilities

- **Rust node gateway:** an unprivileged process observes its own host and selected
  runtime instances. No model, root grant, shell, Docker socket or arbitrary URL
  fetch is included. Later operations need separately approved contracts.
- **Herd on Bastion:** owns agents, exact grants, request admission and result
  provenance. Kernel peer identity supplies the requesting agent. A machine
  certificate identifies a node and never substitutes for that agent.
- **Node-local policy:** independently allows the exact origin, node, capability,
  resource and selected instances. Central policy cannot manufacture local grants.
- **Runtime projection producer:** supplies a protected typed file of known local
  runtime observations. A real Node Home producer and its privileges are still
  to be implemented/qualified; fixture data proves neither deployment nor truth.
- **Source systems:** remain authoritative. Runtime lifecycle never proves
  application readiness, project quality, delivery capacity or device success.

Host resources and runtime inventory are distinct. A runtime entry preserves
logical service, concrete instance, node, mechanism, evidence source and original
source time. Production and development instances retain separate identities.
Unknown execution mechanisms or stale/missing evidence remain unknown.

## Request and result boundary

The agent uses the existing `/capabilities` Unix gateway with
`node.inventory.read`, the enrolled node, resource `inventory`, and empty arguments.
Herd checks the manifest, exact grant, execution budget and deadline before
creating a request. Protected central enrollment selects the instance IDs.
The node initiates outbound HTTPS calls to a separate mTLS node listener: one
poll, followed by one result submission. It exposes no inbound listener. The
operator listener and local .NET EdgeRuntime retain their existing boundaries.

[ADR 013](../09-architecture-decisions/013-readonly-node-gateway.md) records the
experiment's transport, identity, replay and lifecycle decisions.
[`NodeGatewayContracts.cs`](../../../src/Herd.Contracts/NodeGatewayContracts.cs)
defines the strict `herd-node-read/1` request/result schema: request ID, authenticated
origin, own node, exact capability/resource, selected instance IDs, digest and
short deadline. Unknown or duplicate keys, unsupported versions, malformed IDs,
expired requests and over-limit data are rejected. No request can choose a local
path, URL, command, credential or another agent's identity.

Herd accepts only the reply bound to a current pending request and enrolled
certificate. Result provenance includes authenticated node, originating agent,
request ID/digest, capability/resource, original sample and source timestamps.
Runtime state is observational, not a health/readiness assertion. Gateway audit
retains execution and correlation identifiers without credentials or raw prompts.

## Sources, freshness and replay

Bounded local kernel reads supply load, memory and optional CPU/root-disk metrics.
The trusted local typed projection supplies only selected runtime fields. Missing,
unreadable, invalid or stale entries become explicitly unknown; absence never
means a healthy empty inventory. This contract does not include service APIs,
process arguments, environment, logs or actuation.

Current exact grants, node mapping, certificate validity and expiry apply at
admission and delivery. Missing or invalid authorization data fails closed.
The node durably reserves each request before sampling and rejects replays across
restart. Reservations are pruned only after their deadlines; expired requests
are independently inadmissible. Gateway receipts for this read retain no sample
and demand a newly admitted read rather than refreshing cached evidence.
Cancellation/timeout means unavailable or indeterminate, with no automatic retry.

The new one-shot request flow does not use legacy EdgeBatch ingestion. Its
8,192-ID saturation remains fail-closed. Continuous operation needs separate
receipt retention/rotation and soak qualification; no silent eviction may reopen
execution of a still-valid request.

## Ownership and evolution

Node Home is the first intended remote target; Edge Hub, Node Almorox and Bastion
are later candidates. Each node needs independent enrollment, local selection,
policy and operational acceptance. The source experiment uses disposable loopback
credentials and synthetic runtime data, not a live fleet.

Home Assistant remains behind Herd's existing trusted multi-instance connectors.
DomusMind's private Home Assistant integration and family authorization remain
separately owned. Household views must not depend on Herd or Bastion inference.
No broker, general proxy, microfrontend platform or new operator identity is added.

Before real Node Home installation: qualify the actual least-privilege projection
producer, service-account file ownership, CA custody, enrollment/recovery authority,
certificate renewal/rotation, clock behavior, persistent-state failure and measured
resource use. An isolated green test is not operational acceptance.

## Existing evidence and compatibility

- [Legacy edge types](../../../src/Herd.Contracts/Contracts.cs),
  [local command guard](../../../src/Herd.Core/EdgeCommands.cs),
  [registry/replay bounds](../../../src/Herd.Core/EdgeRegistry.cs), and
  [existing .NET loop](../../../src/Herd.EdgeRuntime/Program.cs).
- [Gateway admission](../../../src/Herd.Core/Gateway.cs),
  [kernel identity](../../../src/Herd.Core/Transport.cs), and
  [ControlPlane routes](../../../src/Herd.ControlPlane/Program.cs).
- [Private Home Assistant connector](shepherd-home-assistant-reads.md).
- [Historical minimal benchmark](../07-deployment-view/node-observer-runtime-evaluation.md)
  is evidence for its original fixture only; it does not measure this transport.
