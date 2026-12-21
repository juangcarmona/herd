<!-- pdac-scope: cited -->
<!-- pdac:cite id="UC-READ-OBSERVATIONS" digest="sha256:6c33016475febf1180da49d34febd4b7efae9ceaa7e949ec71ecd9687b7f1ea6" -->
<!-- pdac:cite id="BR-EXACT-GRANTS" digest="sha256:3c591f61727c3379805e3ed2c9b40294d3c17fca58a5dbb226f5209d42ce3fe8" -->
<!-- pdac:cite id="BR-EVIDENCE-PROVENANCE" digest="sha256:6a6fbbebe59411ccde57935fa845b6fb2bfe96b642be8da9b50c312ec1774342" -->
<!-- pdac:cite id="FR-PRIVATE-TELEMETRY" digest="sha256:3f0201094c2d404e0af639180191a372fba2375b6f7795285af3f6bcee33ee51" -->

## Boundary

The gateway keeps its existing kernel principal, manifest and exact-grant checks.
A dedicated Core adapter generates fixed backend queries through Grafana's
existing authenticated proxy. No generic query, URL or administrative tool is
exposed. AgentHost only gains typed capability calls over its existing socket.

Canonical architecture and operational limits live in
[shared telemetry](../../../docs/architecture/05-building-block-view/telemetry-stack.md)
and the [runbook](../../../docs/operations/telemetry-stack.md).

## Evidence and privacy

Metric timestamp expressions retrieve original source times rather than treating
Prometheus evaluation time as observation time. Per-node aliases are normalized
only inside the adapter. Missing, stale, unavailable and partial data remain
explicit. The initial CPU window is configurable among three bounded choices;
current capacity gauges are not presented as historical averages.

Trace ownership comes from retained gateway run metadata. A known inference trace
ID avoids Tempo search-index lag, while returned spans still require exact actor,
execution, node and service matches. Herd service logs require the same actor.
Only technical event metadata is projected, supporting Loki's stream and
per-record forms. Responses and capability receipts cannot retain raw log bodies.

## Export compatibility

The shared privacy contract is enforced before SDK export batching and again in
Alloy. Registered capability identifiers are technical operations; unknown caller
text cannot become a span operation or event code. Token usage is aggregated at
the source for the common stack metric, preserving private per-agent accounting.
Only OTEL settings are restored to IConfiguration, preserving the existing
application-listener boundary. Explicit external selection overrides per-signal
destinations without forwarding stale Aspire authentication headers.

## Failure and migration

Source requests use a fixed destination/credential, no redirects and finite
request/response limits. The existing serialized capability gate can wait up to
the five-second query deadline; this remains a documented limitation rather than
an unverified concurrency refactor. Backend failure never clears or opens model
quarantine. Existing adapters, observers and policy remain available for rollback.

The separate central collector recovery drops samples outside a six-day window
before batching/queues; it does not rewrite timestamps or widen retention. This
delivery does not claim that the prepared native Docker-source filter has been
installed on each host. Live qualification uses fake inference and real shared
telemetry, with separately identified source, runtime and deployment evidence.
