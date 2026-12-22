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

Set `OTEL_SERVICE_NAME` on a dedicated gateway process to identify that service in
logs, traces and metrics. The default is `herd-control-plane` when the setting is
absent or blank. The setting takes precedence over `service.name` in
`OTEL_RESOURCE_ATTRIBUTES`. Names containing control characters are rejected.
All three signals retain the `herd` namespace, build version, one shared instance
ID and deployment metadata from `OTEL_RESOURCE_ATTRIBUTES`. Gateway span attributes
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
failure, cancellation, replay and completed-execution ownership. An isolated
gateway test captures OTLP logs, traces and metrics locally to verify service
identity, resource correlation and content filtering.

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
current-head verification and an idle admission check. Compare every actual
container image ID with the qualified image: Aspire can adopt an existing exited
container with the same name. When that happens, stop the owned Aspire service,
record the old container configuration privately and remove only its verified
exited agent containers, preserving all named volumes, before restarting.
To roll back, restore the
previous source/image/configuration/catalog selection and remove the new exporter
selection. Preserve receipts, conversations, agent volumes and node services.

The separate stack recovery filters logs older than six days before central
batching/queues, leaving a margin below Loki's seven-day ingestion window. Docker
source filtering is also prepared in the infrastructure repository for its next
native-collector rollout. The applied central fix requires no privileged changes
on the other nodes, preserves current timestamps and does not widen retention.
Successful readiness or old searchable records are insufficient proof of log
delivery: inspect accepted/rejected counter deltas and fresh metadata events.

Before describing the conversational path as usable, check the existing configured
inference provider independently. For the current local profile, `/health` must
respond successfully and `/v1/models` must contain the configured model. These
read-only probes do not generate tokens or establish a real agent result. When
authorized, follow them with the bounded `python3 run/smoke_real.py` command and a
bounded conversation through the deployed operator interface. Record specialist
outcomes as well as the root reply; Owl can finish while a consulted agent fails.

The first operator test after this integration found the configured NInfer
service stopped following a CUDA initialization failure at host startup. That
failure preceded telemetry deployment. The failed connection persisted inference
quarantine, so merely starting the provider could not recover Herd. Supervised
recovery preserved control state, started the existing service without changing
model settings, verified idle provider slots and deliberately cleared quarantine
while Herd was stopped. Quarantine must never be cleared automatically.

Repeating that conversation exposed an independent Hawk context failure: several
large topology results exceeded the existing 48,000-byte model-input budget.
Generic read tools now return structured JSON, avoiding double serialization.
Topology evidence bounds escaped device content to 3 KiB and reserves another
1 KiB for provenance and coverage. Results retain matching/omitted device counts,
original observation times and the distinction between cached presence and
liveness. Omitted devices remain unassessed. The regression exercises three
large site reads through a real isolated MAF process; it failed with HTTP 400
before the correction and completed the post-tool model turn afterward.

## Qualification observed on 2026-12-21

The supervised local runtime uses source
`c51d5737d85600f4e8c1408c4fac6137b54104af` and agent image
`sha256:bb04b8b08e32fe60d7f8be72167839b30b9f8554fabd26efaf00c1b71622e3e6`.
Its candidate configuration/catalog and recovery snapshot remain private.
The existing service was started without enabling a new boot schedule. All eight
agent identity checks, gateway readiness and the operator console passed.

On that frozen source, `./run/check.sh` passed, including 36 focused telemetry
assertions and 247 Python tests. Both hosted checks passed.
`HERD_VERIFY_IMAGE=herd-agent:telemetry-c51d573 python3 run/verify_containers.py`
qualified five isolated containers, including a dynamically defined animal,
with fake inference, denied direct networking and preserved restart state.
`run/verify_telemetry_stack.py` qualified four-node metrics, correlated trace/event
metadata and synthetic token usage through the real backends.

After activation, requests from the actual isolated Suricata UID returned six
resource measurements per node, all under 30 seconds old. Hawk and Spider could
query their own event metadata; requests for ungranted resource metrics and a
Suricata-owned trace were denied. Native stack verification reported fresh
four-node samples, forward log progress and zero rejected logs in its two-minute
window. These observations do not establish later availability or a real-model
natural-language result.

Author self-review of the same revision covered the complete base-to-head diff,
exporter selection, SDK filtering, exact grants, source freshness, retained
execution ownership, replay and bounded failure. The resulting corrections
include restoring the SDK's explicit OTEL inputs, rejecting conflicting replay,
excluding peer trace metadata and matching Loki's stream metadata representation.
Regression coverage and the live qualification passed after those corrections.
This was author self-review, not independent review or owner approval.
Delivery remains reviewable in [PR #58](https://github.com/juangcarmona/herd/pull/58).
