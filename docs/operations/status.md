# Implementation and qualification status

On 2026-12-21, the supervised local runtime adopted shared telemetry integration
from Herd revision `c51d5737d85600f4e8c1408c4fac6137b54104af`. All eight agents passed
identity readiness. Suricata read six fresh resource measurements from each of
Bastion, Node Home, Almorox and Edge Hub through Grafana. Hawk and Spider retained
their narrower grants; foreign execution traces and ungranted resource queries
were denied. Metrics, traces and metadata-only events reached the actual stack in
isolated fake-inference qualification. Real-model acceptance remains unperformed.
See [shared telemetry qualification and recovery](telemetry-stack.md#qualification-observed-on-2026-12-21).
This supplements the resident node sources described below; their separate
selected-service coverage and Edge Hub sandbox limitation remain unchanged.

The owner approved and authorized application of the Node Home read-only product
scope on 2026-12-17. This branch applies `CHG-NODE-RUNTIME-OBSERVATIONS` and develops
an isolated Rust node gateway source experiment with machine certificates and
independent central/local grants. See
[ADR 013](../architecture/09-architecture-decisions/013-readonly-node-gateway.md).
Resident read-only clients on Bastion, Node Home and Almorox now return host
resources through real Suricata chat. Node Home also returns five selected container
states. Edge Hub remains uninstalled because its kernel cannot enforce the required
sandbox. See the [query runbook](node-resource-queries.md) for revision-bound evidence,
user-linger and certificate-lifecycle limits. The four-node rollout is incomplete.

The conditional-maintenance source candidate separates a one-minute local monitor,
incident-driven Suri assessment and independently authorized deterministic Castor
cleanup. The network collector moves to thirty minutes; daily Suri summaries remain.
See the [bounded maintenance runbook](conditional-maintenance.md) and
[ADR 012](../architecture/09-architecture-decisions/012-conditional-maintenance.md).
Product apply is recorded; deployment, actual effects and Telegram delivery require
a separate revision-bound runtime receipt.

The current source candidate adds named same-species individuals, versioned
starting profiles, personality snapshots and a SQLite operator catalog. See
[agent definitions](agent-definitions.md) and [ADR 011](../architecture/09-architecture-decisions/011-agent-individual-catalog.md).
This source change does not establish production migration or activation.


The 2026-12-15 pack delivery adds Owl to the supervised seven-agent local runtime.
The operator root opens a persistent conversation with authorized specialist
consultation, clarification, progress and steering. Connections distinguish
configuration, credential presence and actual source verification; read-only
routines require explicit confirmation. See the [pack runbook](pack-conversations.md)
and the [revision-bound delivery record](pack-delivery-2026-12-15.md) for deployment and
qualification evidence.

On 2026-12-15, Herd revision `c4a89102af5372d90127745b7148609672fbf2c5`
was deployed locally. The operator completed Home Assistant authorization in its
provider page. Shepherd then completed a real permitted sensor catalog request
without a room filter and a real sensor state read. The private runtime retains
that conversation and its source activity; sensor identifiers and readings are
not published here. A successful read does not prove revocation.

DomusMind is not configured in the active Herd runtime. Its source correction
and supervised activation work remain in DomusMind PR #390 and issue #387.
Private certificate and configuration preparation has been checked against the
existing deployment; active HTTPS, adult consent, agenda reading and revocation
remain unverified. HouseholdWrites remains disabled in Herd and no production
routine was created. The checkpoints below describe earlier revisions.

Historical native-skills checkpoint (2026-12-13): the supervised local runtime had
six healthy agents and a shared pinned skill catalog. Dolphin receives
`write-like-human` as required through native MAF integration; the remaining
animals have no skill bindings. [Revision-bound qualification and recovery](agent-skills.md#qualification-observed-on-2026-12-13)
records the exact image, complete checks, independent review, bounded model smoke
and local refresh. No new Telegram publication or schedule was activated. The
sections below retain the earlier deployment baseline and its separate evidence.

As of 2026-12-10, Bastion runs the new Herd application from this repository.
The owner explicitly authorized retiring the old application. Aspire now owns
four Docker containers (Suricata, Hawk, Spider, Shepherd) and one host gateway,
all healthy. The former single-process DevUI on port 17632 is stopped. No Git
changes were pushed. The NInfer service retained PID 3282100 throughout cutover;
no model or remote runtime configuration was changed.

[Current deployment and recovery](aspire-containers.md) documents the active
private-LAN interfaces, identity mapping, state volumes, existing timers and
rollback backup. The source branch is `feat/agent-console`.

Additional deployment qualification: four real containers completed fake-inference
MAF/tool round trips with distinct authenticated UIDs; direct TCP/UDP/Docker and
protected writes were denied, identity-header forgery did not change roles,
unknown UIDs were denied, shared model concurrency peaked at one, and operational
state survived a container restart. Real Qwen4 assessments exercised one authorized
read tool for each agent (eight total model requests), with all four executions
recorded by the gateway. A later full Aspire restart retained all four agent
metadata files and restored all four health endpoints. Desktop/mobile light/dark interfaces were rendered with
no script errors or horizontal overflow. Natural-language acceptance subsequently
verified scheduled Suricata health/resources/services reads and Hawk topology
reads without embedding capability identifiers in the user query. The active
gateway is configured to export OpenTelemetry to Aspire; trace retrieval through
the Aspire MCP tool failed during this session, so trace receipt is not certified.

## Collaboration candidate

The current source implements the opt-in [Hawk–Spider investigation](investigations.md): durable server history, authenticated delegation, independently authorized route evidence, shared limits and cancellation. It is separate from the deployed baseline described above. Synthetic process and browser qualification are recorded with the implementation PR; live policy, real-model qualification and deployment are separate.

## Agent console

The active agent pages now provide agent navigation, current-browser-session query
history, execution inspection, requested capabilities, configured budgets, actual
input/output/total usage, effective throughput, median latency, admission occupancy,
queue wait, tool decisions/durations and trace identifiers. No raw prompts or
responses enter gateway telemetry. Each caller sees only its own run history.
The old ledger schema is retained; new finish timings live in a separate file.

Four-container qualification and browser checks passed for light/dark desktop and
mobile, keyboard tabs, preserved drafts on failure, safe Markdown, restored
session queries, run inspection and actual per-UID telemetry isolation. One bounded
real Hawk assessment completed two model calls and two tool reads with measured
usage and durations. Measurements survived a full Aspire restart; NInfer's PID
remained unchanged. See [console definitions and limits](agent-console.md).

## Operator definitions and new animals

The host gateway now provides the trusted-LAN operator console on port 17640.
The agent pages link to adding an animal and editing a definition. JSON/Markdown
editors provide syntax colors, line numbers, deterministic semantic/completeness
diagnostics and formatting. Valid drafts persist privately with revision conflict
checks. Activation waits for idle work and restarts the existing Herd Aspire
service; source manifests and independent grants remain unchanged. New animals
receive reserved identities, distinct volumes/ports and zero grants.

Five real temporary containers, including a catalog-defined new animal, completed
isolated fake-inference MAF flows. The new animal's tool call was explicitly
denied by policy; peak shared inference concurrency remained one. The operator
fixture verifies syntax failure/recovery, creation, reload persistence, keyboard
file tabs and conflict recovery in light/dark desktop/mobile, including four-agent
navigation and a long name. The live UI saved a whitespace-only Hawk manifest
change and activated it through the supervised Aspire restart. All four agent
health endpoints recovered and NInfer retained PID 3282100. A live mobile review
found and corrected navigation overflow that a smaller initial fixture missed.

The revision-bound receipt is `agent-definitions-verification.json`.
See [operator definitions](agent-definitions.md) for private storage, the trusted
LAN boundary, default-deny grants, restart behavior and recovery. No new animal
was left in the live deployment solely for qualification. No real model request,
repair, remote deployment or policy expansion was required for these checks.

## Implemented and locally verified

- Extracted working Suri/Castor/Hawk/Raven compatibility application, Python
  observers, tests and pinned skill catalog; original working source is retained.
- One .NET solution without Local AI Bastion source references; same .NET/MAF
  versions as the working baseline. Original 156 .NET assertions/56 Python tests.
- Generic independent AgentHost, strict declarative manifests for Suricata/Hawk/
  Spider/Shepherd, separate instruction/config/state paths and immutable grants.
- Kernel-verified UDS principals; exact capability/scope enforcement outside the
  agent; fixed deterministic adapters, structured results and metadata audit.
- Durable run/event/operation deduplication; one active run per agent; tool/model/
  duration/input/output/token reservation budgets; bounded retries and HTTP rate.
- Shared central admission across separate client processes; default concurrency
  one, bounded queue, per-principal occupancy, fixed priority with aging.
- Real Linux Landlock/seccomp denials for peer filesystem/config writes and direct
  Docker/IP access; isolated MAF flow works through one inherited gateway socket.
- Bounded edge registration, local read authorization, heartbeat, observed-only
  provenance ingestion, replay protection, offline spool and authenticated reconnect.
- Synthetic MAPE-K incident flow with structured plan, exact independent policy,
  preconditions, idempotency, deterministic transition and verification.
- Liveness/readiness separation, persistent inference quarantine after cancellation,
  circuit/retry/loop tests, durable token counts and OpenTelemetry instrumentation.

Current verification: 234 .NET assertions, 76 Python tests (including killed-gateway
socket recovery and non-socket preservation), 18 pinned skills/70 files,
12 ArcShape sections and all three published executables passed. The published
package completed an isolated MAF/tool round trip with fake inference. NuGet
reported no known vulnerable packages at check time; this is not proof of absence.

The earlier extraction checkpoint remains in `verification.json`. The initial
container cutover receipt is `aspire-container-verification.json`. The console
qualification receipt is `console-verification.json`. Counts are
evidence of these scenarios, not claims of complete security coverage.

## Real integrations exercised without infrastructure mutation

One isolated MAF smoke against `http://127.0.0.1:12415/v1`, model `qwen4-ninfer`,
completed one request and returned `HERD_OK`; actual usage was 522 total tokens
with a 512 output-token cap. No model download, serving configuration or service
restart occurred. The smoke allowed at most two model requests and used one.

Temporary kernel-authenticated gateways read the actual existing household map:
Hawk projected 30 local-site elements, Shepherd projected seven Zigbee devices.
These are cached registry/observation reads, not seven verified live measurements
or a fresh scan. Spider returned a real local route/interface snapshot. Its remote route adapter reads exact-node cached routes from the existing observer map; real cached reads returned seven Node Home routes and six Almorox routes, while synthetic tests verify cross-node filtering. VPN peer handshake health remains unknown. No credentials or raw device payloads are stored
in the committed verification record.

## Deployment boundaries

The active container deployment uses separate numeric UIDs, named state volumes,
read-only roots, no capabilities, no-new-privileges and explicit CPU/RAM/PID limits.
A container-specific Landlock/seccomp launcher permits HTTP listeners and UDS
reconnect while denying outbound TCP, UDP and other socket families. The previous
preconnected-FD host launcher remains tested for single-run host-only use.
Dedicated host-account systemd templates remain an alternative and were not installed.

The host gateway runs as the trusted operator account; this is not a separately
isolated privileged adapter process. Operator policy, manifests, credentials and
raw observation files are outside all containers. LAN clients are trusted; user
login and Internet publication are not provided.

The historical five-minute deterministic observer executes this repository's collector.
The conditional-maintenance candidate changes only its cadence to thirty minutes
and adds a separate lightweight one-minute local monitor; installed timer evidence
is recorded separately.
The existing daily timer now calls Suricata through its bounded API instead of
running three legacy direct-model tasks. Other agents run on demand. Each agent receives its authenticated manifest
identity, node names and exact capability identifiers in the model context. Active Hawk
discovery has a typed adapter but no default grant. HA integration reads sanitized
cached observations; fresh live HA/Zigbee API sampling is not claimed. Long-term
semantic memory and full CRUD for every inventory kind remain deferred.

## Proposed/deferred and next slices

1. Extend operator/user authentication and service supervision from observed needs;
   keep the qualified container boundary and independent exact policy intact.
2. Provision least-privilege deterministic host/HA/network observation sources;
   qualify real model tool use for each role and approve exact discovery targets.
3. Implement and qualify HTTPS/mTLS edge transport and certificate enrollment;
   separately authorize installation on Node Home, Almorox and EdgeHub. Remote
   command transport/result acknowledgments are not implemented; typed local read
   execution and observation delivery are verified.
4. Extend inventory lifecycle and evidence-aware memory from observed demand;
   add approved VPN peer diagnostics without reading private keys.
5. Design exact-bound approval receipts/recovery, then test a chosen real bounded
   action independently. The conditional-maintenance candidate adds only the explicitly
   authorized generated-temporary cleanup exception; other real repairs and
   climate/VPN changes remain unavailable.

Castor is implemented by the opt-in conditional-maintenance candidate described
above; broader Beaver maintenance remains deferred. Elephant and Fox are future
roles only. Owl is implemented by
the later pack delivery described above. No Keycloak,
SPIRE, Kubernetes, mandatory RabbitMQ or graph database was introduced.

## Shepherd delegated DomusMind agenda candidate (2026-12-13)

The implementation candidate adds two typed selected-child reads with private
broker credentials, exact independent grants, metadata-only receipts and isolated
TLS/OAuth/MAF fixtures. [Revision-bound evidence and pending acceptance](../engineering/shepherd-domusmind-verification.md)
separate local verification from CI, independent review, deployment and real access.

Node Home's DomusMind beta.3 deployment does not activate this connector. Verified
HTTPS, persistent OAuth certificate/client configuration, product acceptance, an
authoritative household timezone and adult-selected consent remain incomplete.
Only inactive private templates were prepared; no service or grant was activated.
See [the supervised runbook](shepherd-domusmind.md). Issue #387 remains open.


### Coordinated DomusMind follow-up (2026-12-13)

PR #22 merged as `87a8ac0f8158cbc31696d5764c8edd90becd0bf1` after coordinator
review of its exact `6da2811` head and current CI. That review was not independent. That merge revision is now
actually deployed locally: gateway assembly metadata, immutable image IDs and
all six readiness endpoints were verified; inference was not restarted.
The owner approved the narrow read-only pilot and Europe/Madrid; native product
apply and callback/source-zone corrections are in review branches. The live
runtime still has no DomusMind connection or delegated token. Real TLS/certificate
qualification, adult consent, bounded agenda reading and actual revocation remain
pending. Issue #387 stays open; HouseholdWrites stays disabled. See the
[revision-bound evidence](../engineering/shepherd-domusmind-verification.md).
