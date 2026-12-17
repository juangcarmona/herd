<!-- pdac-scope: cited -->

## Context and authority

The owner approved Node Home as the first target, read-only host and selected
runtime observations, machine certificates, and independent central/local
permissions. `CHG-NODE-RUNTIME-OBSERVATIONS` is applied in this branch. Human merge
accepts that baseline; no real node installation or grant change is authorized.

<!-- pdac:cite id="UC-NODE-RUNTIME-OBSERVATIONS" digest="sha256:55ad4204651c724a7c77acffade216a4da75c7a2ff8e2dca1f1b6b027a60a2dc" -->

## Boundaries

[ADR 013](../../../docs/architecture/09-architecture-decisions/013-readonly-node-gateway.md)
records the source experiment. The existing kernel-authenticated Unix gateway
remains the only agent admission surface. A separate, disabled-by-default mTLS
listener accepts node polls/results only; it exposes no agent or operator route.
Rust initiates both calls and has no inbound listener. The .NET EdgeRuntime stays
in place with its compatibility tests.

Herd derives the originating agent from kernel context, checks its manifest and
exact grant, and takes the selected runtime IDs from protected enrollment policy.
The independent node-local policy must allow the same exact origin, node,
capability and resource, plus the selected instance IDs. Neither policy can grant
the other policy's authority. The `node.inventory.read` resource is `inventory`
and agent arguments must be empty.

## Contract and data

`src/Herd.Contracts/NodeGatewayContracts.cs` defines `herd-node-read/1`: 8 KiB
request, 32 KiB result, at most 32 selected instances, and a two-second request
deadline. These are source-experiment ceilings, pending operational measurements.
Hash the exact UTF-8 request object emitted by Herd, before Rust deserializes it.
Reject duplicate/unknown fields, unsupported versions, mismatched node/IDs/digest,
invalid enums or metrics, expired requests and over-limit data. Node replies use
`observed`, `denied` or `unavailable`; only `observed` may contain a sample.

The Rust `--once` local sampler stays available. `--connect-once --config <path>`
performs one bounded poll and, if admitted locally, one read and result submission.
It has no retry loop or daemon installation. Bounded `/proc` reads and fixed root
filesystem capacity supply host evidence. An owner-controlled typed projection
supplies selected runtime evidence; missing or stale entries become explicitly
unknown. No Docker socket, shell, arbitrary path from a request, process arguments,
logs, service API or mutation is reachable. A real projection producer is separate
work before Node Home deployment.

## Identity, replay and failure

Private trust anchors and exact client-certificate SHA-256 enrollment bind one
certificate to one node. The server validates current mapping again at HTTP
admission/result acceptance; the node checks current local policy before collection
and delivery. Missing or invalid policy denies access. Hostname and chain checks
remain enabled. Fixture certificates prove an isolated boundary, not operational
enrollment. Trust-anchor changes require a reviewed restart.

Central pending state is bounded and removed after completion, cancellation or
deadline. Only a current pending request can accept a result. The node durably
reserves request IDs before reading and prunes only expired reservations, whose
requests are already inadmissible. It rejects replays, including across restart.
Gateway receipts retain no node sample and demand fresh admission for a new read.
Unknown, stale and timed-out evidence never becomes healthy. There is no automatic
retry or inference call.

This path does not use legacy EdgeBatch retention. Its 8,192-ID saturation remains
unchanged and fail-closed. Receipt capacity and a safe rotation procedure, bounded
rate/soak, restart, clock synchronization, CA custody, authorized enrollment and
recovery, certificate renewal/rotation, file ownership and real source privilege
qualification remain gates before any continuous pilot. This change authorizes
neither pilot nor deployment. Home Assistant stays behind its private connectors.
