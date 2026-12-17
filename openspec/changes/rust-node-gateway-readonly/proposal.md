<!-- pdac-scope: cited -->

## Why

The Rust observer currently samples its own host and exits; it cannot yet serve a read requested by an operator or agent through Herd’s authenticated gateway. This candidate defines the smallest end-to-end remote read needed to qualify that boundary, while preserving the existing .NET runtime and its compatibility tests.

<!-- pdac:cite id="UC-READ-OBSERVATIONS" digest="sha256:6c33016475febf1180da49d34febd4b7efae9ceaa7e949ec71ecd9687b7f1ea6" -->

## What Changes

- Add one versioned, bounded, authenticated outbound request/result path between Herd ControlPlane and one enrolled Rust node.
- Bind the originating principal only from Herd’s authenticated local gateway context; bind the remote node from authenticated transport identity.
- Support selected read-only host, systemd and container runtime inventory through a protected projection or narrow helper, pending an explicit source-access decision. No Docker-root access is presumed.
- Preserve the current .NET EdgeRuntime and legacy tests while the Rust path is evaluated.
- Define denial, replay, freshness, saturation and qualification evidence. Keep deployment and live grant changes outside this candidate.

## Capabilities

### New Capabilities

- `rust-node-gateway-readonly`: proposed operator and agent reads of selected inventory from one authenticated node through the existing Herd gateway.

### Modified Capabilities

None. The current observation use case remains the cited baseline; this candidate adds remote authority that it does not define.

## Impact

The Rust observer crate, Herd ControlPlane/Gateway, transport contracts, narrowly scoped inventory source, and isolated integration/security tests. SonarQube is not a runtime source. Home Assistant remains behind its existing trusted multi-instance connector, and DomusMind’s private Home Assistant integration remains separately owned; neither is a dependency.

## Product definition drift

The proposed remote node read and node-to-principal binding extend `UC-READ-OBSERVATIONS`, whose current flow describes gateway authorization and deterministic scoped reads but does not define remote node transport, enrollment, or the two-sided authorization boundary. Draft Product Change `CHG-NODE-RUNTIME-OBSERVATIONS` has been prepared at `docs/product/changes/active/chg-node-runtime-observations/`; its proposed use case and requirement are pending review and have no canonical digest. This OpenSpec candidate does not grant product approval or implementation authority. Resolve that Product Change and the related ADR review before the new remote behavior is implemented.

<!-- pdac-drift ids="UC-READ-OBSERVATIONS" summary="Adds a remote authenticated node read path not defined by the current local observation flow" -->

The citation impact review also checked `BC-INFRASTRUCTURE-OBSERVABILITY`, `BR-EXACT-GRANTS`, `BR-EVIDENCE-PROVENANCE`, `TERM-OBSERVATION`, and `JRN-ASSESS-INFRASTRUCTURE`. These remain applicable baseline vocabulary and rules; no additional neighbor is claimed to authorize remote transport.
