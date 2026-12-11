# Herd living-product roadmap

This is a proposed ordering, not a delivery commitment. The owner brief remains in [herd-direction.md](herd-direction.md). The owner-approved recovered baseline in CHG-INITIAL is applied locally. Broad future intent remains draft in CHG-COLLABORATIVE-HERD; the owner separately authorized a read-only trusted-LAN first prototype. Merge and deployment remain separate. Source baseline: `6861b65`.

| Order | Epic | Existing evidence | Next useful increment / dependency |
| --- | --- | --- | --- |
| 0 | Living Product Foundation | Local Lighthouse adoption, existing ArcShape, initial product proposal | Initial baseline approval/local apply, independent review and CI complete; owner integration pending. Worker qualification is separate in #7 |
| 1 | Agent Runtime and Identity | Generic runtime, manifests, UID mapping, isolation, private state and metadata | Separate type/instance identities and effective grants in an authorized directory; baseline acceptance first |
| 2 | Agent Communication | Strict transport and policy primitives; no message fabric | Durable authenticated bounded request/response; exact communication policy first |
| 3 | Herd Commons | Existing per-agent browser-session consoles | First complete Hawk-to-Spider investigation with persistence, progress, reload and cancellation; epics 1–2 and operator identity decision |
| 4 | Missions | Existing run ledger and per-run budgets | Durable task lifecycle, shared parent budgets, reconciliation and Task/Progress Ledgers; extend the first journey |
| 5 | Councils and Orchestration | Compatibility MAF sequential workflow; no isolated Council | Reproducible Hawk/Spider/Suricata Council compared with a simpler baseline; shared mission budgets first |
| 6 | Infrastructure Knowledge | Scoped cached inventory/routes/HA projections | Scoped durable evidence and provenance; unknown WireGuard relationships remain unknown |
| 7 | Operational Security | Exact grants, negative tests, isolation, synthetic actuation | Communication/knowledge security before their rollout; exact approval receipts before any real mutation |
| 8 | Operations Center | Per-agent usage, timings, queue and policy metadata | A real activity/inference/incident journey; no empty navigation pages or invented metrics |
| 9 | Distributed Herd | Local authenticated edge contracts and offline spool tests | mTLS enrollment/transport, then separately authorized node installation; no remote command claims |
| 10 | Evaluation Lab | Deterministic fake-model/security suites | Versioned connectivity fixtures and single-agent versus collaborative evidence; establish before adaptive orchestration |
| 11 | Herd Studio | Validated private definitions, drafts, conflicts, supervised activation | Team/mission templates and simulation after Council contracts; preserve independent policy |

Security is a prerequisite across every epic. Real repairs, network mutation, deployment and model-server changes retain independent owner authorization. The current lane is supervised local delivery. Native Lighthouse epic automation is previewed conceptually and remains unselected/unqualified.

## Near-term backlog

The tracker was searched before creating [parent epic #2](https://github.com/juangcarmona/herd/issues/2), [foundation/product review #3](https://github.com/juangcarmona/herd/issues/3), [first collaboration #4](https://github.com/juangcarmona/herd/issues/4) and [first Council #5](https://github.com/juangcarmona/herd/issues/5). The roadmap keeps later epics discoverable without creating dozens of redundant issues. Local tracker receipts are in the [evidence directory](evidence/living-product-foundation/).

| Item | Product inputs | Dependencies | Acceptance |
| --- | --- | --- | --- |
| Living Product Foundation | Owner engineering mandate; CHG-INITIAL proposals | None for local adoption | Exact package/ownership evidence; approved/applied baseline with retained byte proof; full verification and independent review; owner integration and exact-SHA completion; no runtime replacement |
| Review recovered baseline and collaborative policy | All CHG-INITIAL artifacts; CHG-COLLABORATIVE-HERD | Reviewable complete proposals | Owner baseline approval and trusted-LAN prototype decision recorded; exact live communication grants remain independently authorized |
| Make Hawk and Spider collaborate | UC-COLLABORATIVE-INVESTIGATION; FR-AGENT-DIRECTORY; FR-AUTHENTICATED-DELEGATION; FR-DURABLE-CONVERSATION; FR-SHARED-INVESTIGATION-BUDGET; FR-CANCEL-COLLABORATION | Owner-accepted baseline, approved/applied narrow prototype delta and current genuine citations | The thirteen-step read-only journey, backend authorization, reload, cancellation and adversarial budget tests |
| First bounded Council | UC-BOUNDED-COUNCIL; FR-FIRST-COUNCIL | Reliable first collaboration, durable mission/ledger/budget contract | Three distinct specialists, structured findings, finite termination, observed costs and baseline comparison |

No item is labeled `ready`, `triaged` or `implemented` without the corresponding supported assessment. `future` pauses functional implementation pending the named product prerequisites. Issue existence does not install or activate workers.

Current foundation evidence and manual-merge completion are in [supervised delivery](supervised-delivery.md). The [factory process review](software-factory-review.md) and [#7](https://github.com/juangcarmona/herd/issues/7) track worker qualification independently of product delivery.
