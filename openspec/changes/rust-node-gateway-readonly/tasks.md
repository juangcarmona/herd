<!-- pdac-scope: cited -->

## 1. Resolve authority and source boundaries

- [ ] 1.1 Resolve and approve `CHG-NODE-RUNTIME-OBSERVATIONS` (or revise this candidate to match it); verify the applied ProductShape overlay and current citations before implementation begins.
- [ ] 1.2 Obtain the required ADR decision for transport, certificate-to-node mapping, enrollment, renewal, rotation and revocation; verify accepted decision text covers failure and outage behavior.
- [ ] 1.3 Select the least-privilege host/systemd/container inventory projection or narrow helper; verify the observer has no root, general Docker socket, shell, arbitrary path or command access. Any helper's necessary privileges require their own reviewed boundary and fixed output projection.
- [ ] 1.4 Approve measured request/result byte ceilings, deadline, schema version and replay retention; verify the values are recorded in the reviewed protocol contract.

<!-- pdac:cite id="BR-EXACT-GRANTS" digest="sha256:3c591f61727c3379805e3ed2c9b40294d3c17fca58a5dbb226f5209d42ce3fe8" -->

## 2. Implement bounded authenticated transport

- [ ] 2.1 Add the versioned strict request/result contract and reject unknown or duplicate fields, unsupported versions, wrong node/resource bindings and caller-supplied principal fields; verify with serialization and negative contract tests.
- [ ] 2.2 Add outbound node transport and authenticated certificate-to-node mapping without replacing the existing .NET EdgeRuntime; verify a local isolated TLS fixture accepts the mapped node and rejects expired, revoked, unmapped and wrong-node identities.
- [ ] 2.3 Bind origin identity from Herd’s existing gateway context and enforce the exact central and independent node-local grants before dispatch; verify allowed requests succeed and denials do not invoke the source adapter.
- [ ] 2.4 Add request/result byte limits, end-to-end deadline, cancellation and indeterminate outcome handling; verify over-limit and slow fixture cases terminate within configured bounds with no automatic retry.

## 3. Add selected inventory and provenance

- [ ] 3.1 Implement only the approved host/systemd/container projection through the reviewed protected source; verify typed output contains no unapproved fields and no other service, command or mutation path is reachable.
- [ ] 3.2 Bind result receipt and observation provenance to node, gateway principal, exact resource, request digest, source timestamp and freshness; verify a mismatched response is rejected and accepted data retains its original source time.
- [ ] 3.3 Enforce replay semantics for same-ID/same-content, same-ID/different-content, expired grants and restart; verify no source re-execution and no freshness refresh after replay.

## 4. Qualify saturation and integration

- [ ] 4.1 Exercise the 8,192 remembered-ID limit and operator-controlled rotation; verify saturation is visible, the next ingestion fails closed, rotation is explicit, and duplicate protection remains intact across restart.
- [ ] 4.2 Run an operator-initiated agent request through the real Herd gateway in an isolated test environment; verify kernel-derived agent principal, node/resource binding, source provenance and stale/unknown reporting without adding a direct operator adapter route.
- [ ] 4.3 Run the complete rejection matrix for wrong node, wrong resource, unknown field, spoofed identity, expired/revoked certificate, expired deadline, byte overflow, replay and stale result; verify each case is denied or surfaced as stale/unknown before unauthorized source access.
- [ ] 4.4 Run existing .NET EdgeRuntime and legacy compatibility tests alongside the new Rust and gateway tests; verify no prior contract or compatibility test regresses.
- [ ] 4.5 Before any continuous pilot is proposed, complete independent review and a bounded soak at the approved rate; verify measured resource use, reconnect, certificate renewal/revocation, restart, stale behavior and saturation/rotation evidence. This task does not authorize deployment or a pilot.

## 5. Refresh delivery evidence

- [ ] 5.1 Refresh OpenSpec/ProductShape citations after the approved Product Change is applied; verify `prodshape citations verify --provider openspec` reports these documents classified and all citations current.
- [ ] 5.2 Record tested revision, exact commands, outcomes, review findings and remaining operational gates in the repository’s verification record; verify claims distinguish implemented, tested, reviewed and deployed states.
