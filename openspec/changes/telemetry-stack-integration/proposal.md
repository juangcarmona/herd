<!-- pdac-scope: cited -->
<!-- pdac:cite id="UC-READ-OBSERVATIONS" digest="sha256:6c33016475febf1180da49d34febd4b7efae9ceaa7e949ec71ecd9687b7f1ea6" -->
<!-- pdac:cite id="BR-EXACT-GRANTS" digest="sha256:3c591f61727c3379805e3ed2c9b40294d3c17fca58a5dbb226f5209d42ce3fe8" -->
<!-- pdac:cite id="BR-EVIDENCE-PROVENANCE" digest="sha256:6a6fbbebe59411ccde57935fa845b6fb2bfe96b642be8da9b50c312ec1774342" -->
<!-- pdac:cite id="FR-PRIVATE-TELEMETRY" digest="sha256:3f0201094c2d404e0af639180191a372fba2375b6f7795285af3f6bcee33ee51" -->

## Why

The operator requested correcting stale log delivery and connecting Herd to the
installed household telemetry stack. The current OTLP attribute names conflict
with the stack's allowlist, and source configuration clearing prevents the SDK
from binding exporter settings. Node metrics already exist for all four machines.

## What Changes

Add an opt-in Grafana query adapter and typed tools for exact-grant resource
metrics, service event metadata and the caller's own retained execution traces.
Normalize node aliases only at the backend boundary. Preserve original sample
times, bounded execution, missing evidence and principal isolation. Export safe
operational metadata under the installed stack contract, without widening agent
network access or publishing backend ports.

## Capabilities

### New Capabilities

- `scoped-telemetry`: a shared telemetry source for the existing scoped observation
  and principal-owned execution inspection contracts.

### Modified Capabilities

None of the existing adapters, independent grants or household source contracts
are replaced. Configuration without the connector retains the existing behavior.

## Product compatibility

This delivery implements the scoped observation and private inspection contracts
materialized by applied CHG-INITIAL. It adds a source adapter rather than changing
canonical product meaning or permissions. No ProductShape artifact or exemption
is created by this change. New runtime capabilities require independently selected
exact grants; installing the connector grants nothing.

## Impact

Contracts, Core, ControlPlane, AgentHost and the preserved AppHost gain the opt-in
connector/exporter selection. The separate infrastructure working tree owns the
log-age filter and collector recovery. Herd does not depend on that repository's
source or runtime packages. Real-model work and retirement of existing observers
remain outside this delivery's automated qualification.
