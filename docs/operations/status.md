# Implementation and qualification status

As of 2026-12-10, this repository is an independent initial Herd implementation.
It is not a production cutover. No changes were pushed and no new service, account,
privileged operation or remote runtime was installed/enabled. The existing Herd,
NInfer and network observation timer remain operational.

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

Final verification: 208 .NET assertions, 72 Python tests, 18 pinned skills/70 files,
12 ArcShape sections and all three published executables passed. The published
package completed an isolated MAF/tool round trip with fake inference. NuGet
reported no known vulnerable packages at check time; this is not proof of absence.

Reproducible check totals, package hashes and commands are in `verification.json`; counts
are evidence of these scenarios, not claims of complete security coverage.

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

## Prepared; operator deployment qualification required

Systemd units, dedicated account definitions, group/file/network restrictions,
resource limits and isolated package commands exist. They have not been installed
or enabled. Simultaneous distinct production UIDs/cgroups were not verified because
this task authorizes only unprivileged temporary processes, and rootless UID mapping
is unavailable. Local UDS authentication and Linux restrictions were verified;
that is narrower than a production security certification.

Active Hawk discovery has a deterministic typed adapter and retained scope tests,
but no default grant. It requires an explicit configured target. Home Assistant
read integration reuses existing sanitized observer data; a newly authenticated HA
API adapter and live Zigbee freshness are not claimed. New agents are not connected
to production timers. Operational metadata is persisted per agent; long-term
semantic memory and full CRUD for every inventory resource kind remain deferred.

## Proposed/deferred and next slices

1. Review/install dedicated users and packages, then qualify all four simultaneous
   production identities, protected files, cgroups, egress denial and graceful stop.
2. Provision least-privilege deterministic host/HA/network observation sources;
   qualify real model tool use for each role and approve exact discovery targets.
3. Implement and qualify HTTPS/mTLS edge transport and certificate enrollment;
   separately authorize installation on Node Home, Almorox and EdgeHub. Remote
   command transport/result acknowledgments are not implemented; typed local read
   execution and observation delivery are verified.
4. Extend inventory lifecycle and evidence-aware memory from observed demand;
   add approved VPN peer diagnostics without reading private keys.
5. Design exact-bound approval receipts/recovery, then test a chosen real bounded
   action independently. All real repairs, climate/VPN changes remain unavailable.

Owl, Beaver, Elephant and Fox are documented future roles only. No Keycloak,
SPIRE, Kubernetes, mandatory RabbitMQ or graph database was introduced.
