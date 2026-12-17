<!-- pdac-scope: cited -->

## Context

The Rust program in `run/prototypes/node-observer` is a one-shot local `/proc` sampler with no transport or authorization. Herd’s existing gateway resolves the local caller from kernel identity and applies exact grants; the current .NET EdgeRuntime remains active and must retain its compatibility tests. ADR 005 records local own-node observation and defers distributed HTTPS/mTLS pending explicit enrollment and certificate-to-node mapping review.

<!-- pdac:cite id="UC-READ-OBSERVATIONS" digest="sha256:6c33016475febf1180da49d34febd4b7efae9ceaa7e949ec71ecd9687b7f1ea6" -->

## Goals / Non-Goals

**Goals:** qualify an agent-originated read initiated by an operator through the actual Herd gateway to one explicitly authorized node; preserve provenance and freshness; reject invalid bindings before source access; bound bytes, deadlines and replay state; retain the .NET path. This adds no operator identity or direct operator-to-adapter endpoint.

**Non-Goals:** fleet rollout, replacing .NET, arbitrary command execution, actuation, Docker-root access, SonarQube runtime queries, Home Assistant access, model inference, provider or DNS status, deployment, or live grant changes.

## Decisions

### Request and identity boundary

Use a versioned strict JSON envelope over a node-initiated outbound mTLS session. The client certificate maps to exactly one registered node. Herd derives the origin agent from the gateway’s existing kernel-authenticated request context and binds that principal to the remote request; the node cannot assert it. Both endpoints reject unknown or duplicate fields, unsupported versions, malformed bindings, expired messages and over-limit bodies. The exact protocol and mTLS lifecycle remain subject to ADR review.

### Authorization and read surface

Require both an exact Herd grant and an independent node-local grant for the node, capability and resource. Start with fixed host, systemd and container runtime inventory projections. The source must be a protected projection or narrow helper with least privilege; whether that source can be read safely without root or Docker socket access is an open decision. No arbitrary path, endpoint, process argument or command is accepted.

### Limits and evidence

For review, propose an 8 KiB maximum request body, 32 KiB maximum result body and 2 second end-to-end deadline. These are candidate ceilings, not accepted defaults; benchmark the selected source and approve limits before implementation. Preserve request ID, content digest, execution/correlation IDs where available, node identity, gateway principal, exact capability/resource, decision, source timestamp and freshness. A replay may return the original receipt only while current authorization remains valid, and never refreshes sample time. Same ID with different content is a conflict. An ambiguous timeout is indeterminate and is not retried automatically.

### Capacity and qualification

Preserve the current 8,192 remembered-ID ingestion bound as an explicit saturation condition. Qualification must demonstrate behavior at capacity, safe operator-controlled rotation, no duplicate execution after restart/replay, and no silent eviction before any continuous pilot can be considered. This candidate grants no pilot or deployment authority.

### Certificate lifecycle

The required lifecycle includes enrollment, node mapping, expiry, renewal, revocation, key rotation, revocation-feed outage behavior and in-flight request handling. Who may enroll, renew, revoke or recover a node, certificate lifetime, renewal overlap and availability policy remain open decisions for the owner and ADR review. Until resolved, no generated or self-signed test credential is evidence of operational enrollment.

### Service boundaries

SonarQube quality-gate and project APIs are not runtime inventory. Home Assistant remains behind Herd’s existing trusted multi-instance connector, while DomusMind’s private Home Assistant integration remains separately owned. Neither is called by, required for or configured through this candidate.

## Risks / Trade-offs

The gateway can correctly bind the requester and node while the local inventory source still leaks host detail; its projection and privilege boundary need independent review. TLS authenticates the node but does not prove inventory truth. Replays, stale samples, revocation and saturated bounded state must remain visible as distinct outcomes. Strict versioned schemas make incompatible field changes deliberate and reviewable.

## Open Questions

- Which protected projection or narrow helper provides host, systemd and container inventory without granting root or Docker socket access?
- What exact TLS/mTLS transport, trust anchors, enrollment authority, certificate lifetime, renewal process, rotation overlap, revocation source and outage policy will ADR review accept?
- Are 8 KiB request, 32 KiB result and 2 second deadlines sufficient for the selected source, and what exact configured resource catalogue and output fields are allowed?
- What operator-owned procedure rotates bounded receipt/replay state at 8,192 entries without silently reopening replay, and how is restart continuity proven?
- Which schema version and compatibility policy will Herd accept for the first transport?
