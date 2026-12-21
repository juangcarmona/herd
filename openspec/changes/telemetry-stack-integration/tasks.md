<!-- pdac-scope: cited -->
<!-- pdac:cite id="UC-READ-OBSERVATIONS" digest="sha256:6c33016475febf1180da49d34febd4b7efae9ceaa7e949ec71ecd9687b7f1ea6" -->
<!-- pdac:cite id="BR-EXACT-GRANTS" digest="sha256:3c591f61727c3379805e3ed2c9b40294d3c17fca58a5dbb226f5209d42ce3fe8" -->
<!-- pdac:cite id="BR-EVIDENCE-PROVENANCE" digest="sha256:6a6fbbebe59411ccde57935fa845b6fb2bfe96b642be8da9b50c312ec1774342" -->
<!-- pdac:cite id="FR-PRIVATE-TELEMETRY" digest="sha256:3f0201094c2d404e0af639180191a372fba2375b6f7795285af3f6bcee33ee51" -->

## 1. Source and stack recovery

- [x] Confirm running versions, data source UIDs, private endpoints and privacy contract.
- [x] Reproduce stale/fresh log delivery together in an isolated stack and qualify privacy/queue recovery.
- [x] Apply the central log-age guard with a prior-config backup and verify accepted/rejected deltas.
- [x] Align OTLP names, safe event fields and aggregate usage without changing private per-agent accounting.
- [x] Add optional exact-grant query clients and typed AgentHost tools.
- [x] Test malformed scope, peer metadata, original sample times, bounded failure and replay.

## 2. Qualification and delivery

- [x] Qualify four-node reads and .NET metrics/trace/log delivery using synthetic inference and the actual stack.
- [x] Pass the complete implementation-head repository gate with the pinned Rust/Cargo toolchain.
- [x] Record the reviewed revision, author self-review, findings and actual checks.
- [x] Activate the authorized local runtime with recoverable configuration/catalog/state and verify actual per-UID reads.
- [x] Publish a ready-for-review PR with revision-bound verification and remaining limitations.

## 3. Separate follow-up

- [ ] Install the prepared source-side Docker-history filter through the infrastructure operator's native-collector rollout.
- [ ] Perform separately authorized real-model natural-language acceptance before claiming it.
- [ ] Qualify token renewal and a later Grafana proxy API migration before their current limits are reached.
