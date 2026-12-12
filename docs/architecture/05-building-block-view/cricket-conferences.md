# Cricket conference mission

The owner requested Cricket implementation and nightly research on 2026-12-12.
The bounded intent is materialized by
[CHG-CRICKET-CONFERENCES](../../product/changes/completed/chg-cricket-conferences/change.md).
Review, main acceptance and local runtime qualification remain distinct.

<!-- pdac:cite id="UC-FIND-CONFERENCE-CFPS" digest="sha256:f401fbe4c5e325becef2088b25da118223286ecb8791a9b090e83eb0c69d746f" -->
<!-- pdac:cite id="FR-CRICKET-CONFERENCE-NOTICES" digest="sha256:43803b0e11247063f0bf60f61b1ff8c83ad914463d3316fc68ee55bd3d8442c6" -->

```mermaid
flowchart LR
  I[Public CFP indexes] --> C[Operator collector: fixed public reads]
  P[Primary CFP page] --> C
  U[Editable private speaker profile] --> C
  C --> S[Bounded private snapshot]
  A[Isolated Cricket AgentHost] -->|Exact authenticated read| G[Existing gateway policy]
  G --> S
  A -->|Existing shared admission| M[Existing local model]
  A --> R[Operator runner: validate candidate IDs]
  R --> Q[Private durable opportunity outbox]
  Q --> N[Daytime notifier: primary revalidation]
  N --> T[Existing paired private Telegram group]
```

Keep public collection and delivery in the trusted operator integration. Cricket
retains the established AgentHost identity, finite budgets and denied direct
network/credential access. A fixed snapshot capability is sufficient for this
mission; a generic browser tool, arbitrary URL fetcher or new broker is unnecessary.
The collector/runner/notifier are commands in one module, not new service tiers.

The gateway accepts only the configured absolute snapshot path, fresh timestamps
and a bounded payload. No source-selected path reaches the filesystem. The model
may recommend only candidate IDs already in that snapshot, with bounded topic-fit
and title suggestions. Deterministic notices retain primary deadlines and URLs.
External prompt injection can affect suggestion quality but cannot issue grants,
submit applications, expose tokens or change delivery targets.

The operator profile and SQLite history are private, visible and correctable.
Daily completed-run keys and per-opportunity closing instants supply distinct
research and delivery deduplication. Failed runs, unsuccessful notification and
empty successful results remain distinct. Notification retries recheck primary
closing evidence and the private destination. Quiet hours are enforced by the
notifier as well as calendar templates. Lost send acknowledgements can duplicate a
message; delivery is not exactly-once. A newer primary deadline awaits fresh
research instead of being silently promoted from an old queue entry.

The initial source and profile coverage is deliberately bounded, documented in
the [operator runbook](../../operations/cricket.md). A separate future product
change can extend verified platforms, feedback channels, applications or new
missions. This change does not authorize them.
