# Shared telemetry boundary

The optional Grafana connector implements the existing scoped observation and
principal-owned execution metadata contracts. The delivery scope is recorded in
[OpenSpec](../../../openspec/changes/telemetry-stack-integration/proposal.md), with
current product citations. The [operator runbook](../../operations/telemetry-stack.md)
defines configuration, limits, qualification and recovery.

```mermaid
flowchart LR
  A[Isolated AgentHost] -->|Typed request over authenticated UDS| G[Gateway exact policy and budgets]
  G --> Q[Fixed telemetry query adapter]
  Q -->|Viewer credential; fixed source UID| F[Private Grafana]
  F -->|Internal query APIs| B[Prometheus, Loki and Tempo]
  G -->|OTLP metadata| C[Existing local Alloy]
  C -->|Privacy filter before queues| H[Central household collector]
  H --> B
```

The gateway alone holds query credentials. Agent name parameters never establish
identity; SO_PEERCRED and exact independent grants still govern requests. A
Viewer account does not provide per-label isolation, so the adapter generates
selectors and validates returned scope. Host telemetry from the current
trusted-network ingestion boundary is not cryptographic node attestation.

Metrics retain original source sample times separately from query evaluation
time. Logs project technical metadata and exclude bodies. Shared Herd service
logs are restricted to the caller, and trace summaries exclude foreign spans
even when one distributed trace contains several agents. The server may resolve
a known trace ID from its own existing execution metadata; caller-supplied trace
IDs and arbitrary query languages are not accepted. Source failure returns a
bounded unavailable/unknown outcome and does not quarantine inference.

Exporter selection is explicit. Only OTEL configuration is restored after the
gateway clears implicit host configuration, preserving the Unix/TCP listener and
policy boundaries. Safe operational events are filtered before SDK export
batching and again by Alloy before persistent queues. Existing per-agent usage
accounting remains private while the common token metric is aggregated at source.

No source or project reference to the infrastructure repository is introduced.
Alloy and backend lifecycle remain infrastructure responsibilities. Existing node
observers remain available; telemetry adoption does not retire their independent
enrollment, selected runtime evidence or authorization contract.

Conversational reads share the existing input budget with instructions, tool
definitions and prior results. Generic read tools return structured JSON.
Legacy topology projections bound escaped device content to 3 KiB, reserving
1 KiB for source metadata and coverage counts. Matching and omitted counts make
partial coverage explicit; site/camera filtering and source timestamps remain
enforced. Model availability and specialist completion require separate live
qualification from the fake-inference telemetry path.
