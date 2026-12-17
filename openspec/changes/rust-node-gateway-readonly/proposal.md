<!-- pdac-scope: cited -->

## Why

The approved first slice is a read of host resources and selected runtime instances on Node Home, with independently enforced central and node-local grants. This delivery qualifies that boundary in isolation while preserving the existing .NET runtime and its compatibility tests.

<!-- pdac:cite id="UC-READ-OBSERVATIONS" digest="sha256:6c33016475febf1180da49d34febd4b7efae9ceaa7e949ec71ecd9687b7f1ea6" -->

<!-- pdac:cite id="UC-NODE-RUNTIME-OBSERVATIONS" digest="sha256:55ad4204651c724a7c77acffade216a4da75c7a2ff8e2dca1f1b6b027a60a2dc" -->

## What Changes

- Add one versioned, bounded, authenticated outbound request/result path between Herd ControlPlane and one enrolled Rust node.
- Bind the originating principal only from Herd’s authenticated local gateway context; bind the remote node from authenticated transport identity.
- Support selected read-only host resources and runtime inventory through bounded local kernel reads and a protected typed runtime projection. A real projection producer is a separate qualification gate; no Docker-root access is presumed.
- Preserve the current .NET EdgeRuntime and legacy tests while the Rust path is evaluated.
- Define denial, replay, freshness, saturation and qualification evidence. Keep deployment and live grant changes outside this candidate.

## Capabilities

### New Capabilities

- `rust-node-gateway-readonly`: agent reads of selected inventory from one authenticated node through the existing Herd gateway.

### Modified Capabilities

None. The applied Product Change supplies the new use case and requirement.

## Impact

The Rust observer crate, Herd ControlPlane/Gateway, transport contracts, narrowly scoped inventory source, and isolated integration/security tests. Home Assistant remains behind its existing trusted multi-instance connector, and DomusMind’s private Home Assistant integration remains separately owned; neither is a dependency.

## Product authority

The owner explicitly approved and authorized application of `CHG-NODE-RUNTIME-OBSERVATIONS` on 2026-12-17. The change is applied at `docs/product/changes/completed/chg-node-runtime-observations/`; the canonical use case and requirement are cited here. Human merge accepts that model baseline. ADR 013 defines the source experiment, with operational certificate lifecycle and real installation still deferred.

<!-- pdac:cite id="FR-NODE-RUNTIME-OBSERVATIONS" digest="sha256:a25a30d09b35fdce7e1f4ae5d135ee8dd246721333aa7c3caf1e677c770f772c" -->

The citation impact review also checked `BC-INFRASTRUCTURE-OBSERVABILITY`, `BR-EXACT-GRANTS`, `BR-EVIDENCE-PROVENANCE`, `TERM-OBSERVATION`, and `JRN-ASSESS-INFRASTRUCTURE`. These remain applicable baseline vocabulary and rules; no additional neighbor is claimed to authorize remote transport.
