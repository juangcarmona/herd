<!-- pdac-scope: cited -->

## 1. Resolve authority and source boundaries

- [x] 1.1 Owner approved and authorized application of `CHG-NODE-RUNTIME-OBSERVATIONS`; validated the approved overlay and inspected the CLI preview before applying it in the branch.
- [x] 1.2 Record ADR 013 for the isolated source experiment: exact certificate-to-node mapping and fail-closed protected policy, with production enrollment, renewal, rotation and recovery explicitly deferred.
- [x] 1.3 Selected bounded local kernel reads and an owner-controlled typed runtime projection. The observer has no root, Docker socket, shell or caller-selected path. A real projection producer and its privileges remain a deployment gate.
- [ ] 1.4 Approve measured request/result byte ceilings, deadline, schema version and replay retention; verify the values are recorded in the reviewed protocol contract.

<!-- pdac:cite id="BR-EXACT-GRANTS" digest="sha256:3c591f61727c3379805e3ed2c9b40294d3c17fca58a5dbb226f5209d42ce3fe8" -->

## 2. Implement bounded authenticated transport

- [x] 2.1 Added strict versioned request/result contracts; Rust, focused .NET and cross-process negative checks cover malformed payloads, wrong bindings and caller-supplied principal fields.
- [ ] 2.2 Add outbound node transport and authenticated certificate-to-node mapping without replacing the existing .NET EdgeRuntime; verify a local isolated TLS fixture accepts the mapped node and rejects expired, revoked, unmapped and wrong-node identities.
- [x] 2.3 Bound origin identity from Herd's kernel-authenticated gateway context and enforced central plus independent node-local exact grants. The isolated cross-process fixture exercises allowed and denied reads.
- [ ] 2.4 Add request/result byte limits, end-to-end deadline, cancellation and indeterminate outcome handling; verify over-limit and slow fixture cases terminate within configured bounds with no automatic retry.

## 3. Add selected inventory and provenance

- [x] 3.1 Implemented bounded host sampling and selected typed runtime projection reads, with unknown evidence for missing/stale sources. Real Node Home projection production is not implemented.
- [x] 3.2 Bound accepted results to node, kernel principal, resource and request digest, preserving original source timestamps; focused .NET and cross-process checks reject mismatches and verify retained sample age.
- [ ] 3.3 Enforce replay semantics for same-ID/same-content, same-ID/different-content, expired grants and restart; verify no source re-execution and no freshness refresh after replay.

## 4. Qualify saturation and integration

- [ ] 4.1 Before continuous operation, qualify gateway receipt retention/rotation and legacy 8,192-ID ingestion saturation independently. The new bounded pending-read flow does not use legacy EdgeBatch ingestion.
- [ ] 4.2 Run an operator-initiated agent request through the real Herd gateway in an isolated test environment; verify kernel-derived agent principal, node/resource binding, source provenance and stale/unknown reporting without adding a direct operator adapter route.
- [ ] 4.3 Run the complete rejection matrix for wrong node, wrong resource, unknown field, spoofed identity, expired/revoked certificate, expired deadline, byte overflow, replay and stale result; verify each case is denied or surfaced as stale/unknown before unauthorized source access.
- [ ] 4.4 Run existing .NET EdgeRuntime and legacy compatibility tests alongside the new Rust and gateway tests; verify no prior contract or compatibility test regresses.
- [ ] 4.5 Before any continuous pilot is proposed, complete independent review and a bounded soak at the approved rate; verify measured resource use, reconnect, certificate renewal/revocation, restart, stale behavior and saturation/rotation evidence. This task does not authorize deployment or a pilot.

## 5. Refresh delivery evidence

- [x] 5.1 Refreshed OpenSpec/ProductShape citations after the authorized apply; verification reports 206 current citations, zero stale/tampered/unresolved citations and 45 classified documents.
- [ ] 5.2 Record tested revision, exact commands, outcomes, review findings and remaining operational gates in the repository’s verification record; verify claims distinguish implemented, tested, reviewed and deployed states.

## Source experiment evidence

- Rust 1.91.1: `./run/check_node_observer.sh` passed 12 unit tests, two CLI tests and the locked release build.
- `dotnet run --project tests/Herd.NodeGateway.Tests --disable-build-servers` and `dotnet build src/Herd.ControlPlane --disable-build-servers -m:1 --nologo` passed.
- `python3 -m unittest discover -s tests -p test_node_gateway_integration.py -v` passed six disposable-PKI/process tests: real kernel gateway to Rust, central/local denials, original age and stale/unknown projection, listener isolation, reused-connection revocation, strict/oversized results and a cancelled incomplete body.
- The first integration run caught the old startup listener allowlist rejecting the newly configured node listener. The correction admits only its exact validated HTTPS authority; the six tests then passed.
- The fixture registers its actual local process UID as an agent; it does not prove a deployed distinct-account operator/AgentHost journey. Runtime data is synthetic, host samples are local, and no real node or inference service is contacted.
- Full repository verification, final exact-head independent review, hosted CI and operational qualification are recorded separately in the PR. Unchecked lifecycle, retention, soak and deployment tasks remain deferred.
