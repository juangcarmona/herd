# Shared telemetry integration

Herd can export OTLP metrics, traces and metadata-only events to the household
Alloy collector and query the existing Grafana data sources. The connector is
optional; source definitions do not acquire grants by installing it.

## Export

Set `HERD_OTLP_ENDPOINT` on the existing Aspire service, for example
`http://172.29.0.1:4318` for the verified Bastion Alloy receiver. AppHost passes
explicit HTTP/protobuf settings for all three signals to the gateway. When unset,
the existing Aspire exporter configuration remains selected. Do not mount
collector credentials or open TCP egress in AgentHost containers.

The gateway restores only an allowlist of OTEL environment inputs after clearing
application configuration. It does not re-enable implicit Kestrel listeners or
environment-controlled policy. This is necessary because the SDK's DI exporter
options use `IConfiguration`. SDK buffering/export failure does not alter source
read authorization or inference quarantine.

The service remains `herd-control-plane`, with namespace `herd`, a build version
and one opaque instance ID shared by all signal providers. Gateway span attributes
use `herd.execution.id`, `herd.agent.id` and the fixed capability as `rpc.method`.
Capability metrics use `result`; the common token counter aggregates without an
agent dimension. The existing per-agent usage ledger and console stay separate.

OTLP logs are enabled by `HERD_OTLP_LOGS=1`, which AppHost sets for external
collection. A processor removes bodies, formatted messages, exceptions and
unapproved fields before the batch exporter. Audit events supply only technical
event/error codes and opaque agent/execution identifiers. Worker completion can
report one of seven fixed failure categories without sending exception text.
The shared collector repeats the metadata-only privacy enforcement before disk
queues. This integration does not make full application log bodies available.

## Query connection and exact grants

Add the optional `telemetryQuery` object to protected gateway configuration:

```json
{
  "telemetryQuery": {
    "endpoint": "http://192.168.0.2:3000",
    "credentialFile": "/private/operator/credentials/grafana.token",
    "services": ["herd-control-plane", "litellm"]
  }
}
```

Use a dedicated Grafana Viewer service account. Store its token in a small
mode-0600 file within a protected directory; do not use the initial administrator
password. The live enrollment uses a 30-day token and requires operator renewal.
The current LAN connection is HTTP within the existing trusted network; the
WireGuard route encrypts inter-site transport. No publisher-level identity or
additional TLS protection is claimed by this setup. Grafana OSS Viewer can query
data sources broadly: Herd's gateway is responsible for narrowing every request.

| Capability | Exact resource | Tool and behavior |
| --- | --- | --- |
| `telemetry.metrics.read` | `resources` | `ReadNodeTelemetry(node, lookbackMinutes=15)` returns current CPU, RAM, root capacity and load with per-measurement source time |
| `telemetry.logs.read` | Configured exact service ID | `ReadServiceTelemetryEvents(node, service, lookbackMinutes=15)` returns at most 100 metadata-only events |
| `telemetry.traces.read` | Configured exact service ID | `ReadOwnExecutionTrace(node, service, executionId)` returns at most 50 authorized spans from one trace within the last hour |

The caller also needs the capability and node in its manifest and an independent
exact capability/node/resource grant. Only 5-, 15- and 60-minute windows are
accepted. The resource metrics are current gauges; the window applies to CPU
rate calculation, not to an invented historical RAM average. Units and original
sample times are returned. Missing measurements are unknown/partial; samples
older than 90 seconds remain stale. Herd's `node-almorox` maps to the backend's
`node-almo` only at the adapter boundary.

Queries use fixed PromQL/LogQL/TraceQL templates through provisioned Grafana UIDs
`prometheus`, `loki` and `tempo`. Backend ports remain inside Compose. The runtime
never runs SSH or Docker commands. It follows no redirects and limits each
operation to five seconds, 256 KiB of backend input and 24 KiB of projected output.
The existing global capability gate remains held during that bounded operation;
other capability reads can therefore wait up to the source deadline. Existing
per-run budgets and receipt capacity remain enforced.

Herd service events must belong to the authenticated agent. Both Loki's stream
metadata and per-record metadata representations are supported; conflicting
identity is rejected. Trace requests require retained execution ownership, even
after run closure, and every span is filtered again by node, service, execution
and agent. The existing inference trace ID avoids Tempo's eventual search-index
delay. When no known ID exists, bounded search can legitimately return unknown
while indexing or sampling prevents a match. Raw evidence is not persisted in
capability receipts; replay requires a fresh bounded request.

## Qualification and rollback

Run the complete `./run/check.sh` gate. The focused .NET telemetry suite covers
arguments, authorization, privacy, source timestamps, response bounds, source
failure, cancellation, replay and completed-execution ownership.

The separate live-stack command uses a temporary gateway, its own state and
identity mapping, and one fake OpenAI response. It emits synthetic operational
telemetry and queries the real stack, without calling a real model or replacing
any service:

```bash
python3 run/verify_telemetry_stack.py \
  --credential-file /private/operator/credentials/grafana.token \
  --temporary-base /private/short-temporary-base
```

The temporary base must keep the generated Unix socket path below 100 characters.
Qualification checks all four nodes, correlated trace/event metadata and measured
synthetic token usage. It does not establish a natural-language real-model result.

Before promotion, preserve a consistent control-state and SQLite catalog backup,
the prior service drop-ins, private configuration and image. Activate only after
current-head verification and an idle admission check. To roll back, restore the
previous source/image/configuration/catalog selection and remove the new exporter
selection. Preserve receipts, conversations, agent volumes and node services.

The separate stack recovery filters logs older than six days before central
batching/queues, leaving a margin below Loki's seven-day ingestion window. Docker
source filtering is also prepared in the infrastructure repository for its next
native-collector rollout. The applied central fix requires no privileged changes
on the other nodes, preserves current timestamps and does not widen retention.
Successful readiness or old searchable records are insufficient proof of log
delivery: inspect accepted/rejected counter deltas and fresh metadata events.
