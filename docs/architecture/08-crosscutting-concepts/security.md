# Security model and adversarial review

## Trusted and untrusted components

Agents, prompts, model output and external observations are untrusted. The
operator-owned policy/manifests, gateway process, deterministic adapter code and
Linux kernel are trusted. A compromised gateway is inside this trust boundary;
this release does not claim a separate isolated privileged adapter process.
The gateway account should own only the access each adapter actually requires.

```mermaid
flowchart LR
  U[Untrusted model and source content] --> A[Restricted agent UID]
  A -->|Kernel-authenticated UDS connection| G[Trusted gateway policy]
  G -->|Exact typed operation| D[Trusted deterministic adapter]
  D --> I[Infrastructure / approved read-only observation source]
  A -. denied: outbound IP, config writes, peer reads .-> I
  O[Trusted operator] -->|Protected files and dedicated UID mapping| G
```

A request must match the authenticated principal's independent grant, requested
manifest capability, logical node and exact resource. Execution budgets, expiry,
strict arguments and replay checks follow. Unknown/missing policy aborts startup;
unknown capabilities fail closed. No human/model assertion bypasses those checks.
`ApprovalRequired` never executes because real approval token issuance is not
implemented. No real mutating capabilities are registered.

## Threats and controls

| Threat | Deterministic control | Remaining limitation |
|---|---|---|
| Agent identity spoofing/confused deputy | SO_PEERCRED UID; unique mapping; no agentId parameter | Docker numeric UID mapping must remain unchanged |
| Capability or target escalation | Exact grant + manifest scope + strict typed arguments | Trusted operator can intentionally change grants |
| Model/observation prompt injection | No shell; no implicit grant; external data has no authority | Model reasoning/text can still be misleading |
| Direct Docker/admin/inference access | Container UDS mount only; Landlock denies TCP, seccomp denies UDP; no Docker socket | Host gateway remains trusted |
| Peer state/configuration theft | Landlock allowlist; independent UID; protected application/policy | Host administrator remains trusted |
| Replay or repeated actions | Persistent reservation, exact-content idempotency, duplicate events | Indeterminate crash receipt requires operator review |
| Runaway tools/GPU consumption | Input/transport envelopes, model/tool counts, queue, concurrency, ledger, deadline, retries | Other NInfer applications remain outside Herd limits |
| Uncertain inference cancellation | Persisted quarantine, liveness/observers stay available | Operator must verify quiescence before clearing |
| Compromised edge | Node-bound grants, observed-only provenance, size/rate limits | An edge can fabricate its own measurements |
| Stale/out-of-order observations | Source timestamps, newer-sample preservation, freshness interval | No physical truth guarantee or complete LAN visibility |
| Credential exposure | Broker-only environment refs; sanitized collectors; metadata audit | Operator must provision credentials outside agent paths |
| Unsafe remediation/lateral movement | Only synthetic actuator; no general shell or remote admin keys | Real actuation requires a separate reviewed slice |

## Review findings corrected during implementation

1. An actual Linux test proved Landlock ABI 8 did **not** prevent the operator UID
   connecting to Docker's Unix socket. The launcher now opens the gateway first,
   closes all other inherited descriptors, sanitizes environment, then blocks
   all new socket/connect syscalls, ptrace/process memory access, pidfd_getfd,
   io_uring and handle-based filesystem bypasses. The isolated MAF flow and direct
   Docker/network denial tests pass together. AF_UNIX filtering is insufficient.
2. A Minimal API overload initially discarded asynchronous JSON results. Explicit
   `Task<IResult>` endpoint signatures now return tickets/results; real-process
   integration tests verify payloads, not merely HTTP status.
3. Delayed edge samples could replace newer observations, and duplicate batch IDs
   were not content-bound. Newer timestamps win; conflicting replay is rejected.
4. Model cancellation now persists quarantine and run closure cancels active work.
   Releasing a local semaphore alone would not prove upstream GPU work stopped.
5. Missing per-run aggregate token reservations and HTTP rate limits were added.
   Actual token accounting and run metadata are durable; retries remain bounded.
6. Local adapters reject remote node claims, avoiding local measurements being
   presented as observations of another machine.
7. Unexpected upstream transport disconnects also persist quarantine: a missing HTTP status cannot prove that GPU work stopped. A fake-server disconnect test verifies that case.
8. Real-source qualification exposed the legacy map's nested `topology.observed_routes` layout; the remote-route adapter and synthetic fixture now use that actual schema rather than reporting an absent top-level field.
9. Pending edge health samples expire after one hour, preventing an old rejected
   batch from trapping a reconnecting node indefinitely.

## Verification boundaries

Verified on this host: real UDS peer authentication; identity-header rejection;
Suricata cannot initialize as Spider; malicious argument denial; scope/grant
checks; expired requests; persistent deduplication; simulation preconditions;
model loop/retry/cancellation bounds; separate-client process admission; real
Landlock filesystem denial; Docker/IP socket denial; and an isolated MAF run with
both fake and actual NInfer responses.

Container deployment qualification additionally verifies four simultaneous numeric
UIDs, unknown UID denial, read-only roots, dropped capabilities, no-new-privileges,
CPU/RAM/PID limits, direct TCP/UDP denial and independent state persistence across
restart. These checks use real Docker containers; they do not fake peer identity.
The host-only launcher and its preconnected-FD behavior remain separately tested.

Not certified: isolated privileged adapters, distributed mTLS identities, remote
command transport, live HA API credentials, authoritative VPN peer handshake
health or real remediation. The gateway still runs under the trusted operator
account. Agent pages trust LAN users and do not implement per-user authentication.
No test installs anything remotely. The owner-authorized cutover did replace the
local old application and migrate existing timer commands, while leaving inference
and remote SSH observers unchanged.

Primary mechanism references: [Linux Landlock](https://docs.kernel.org/userspace-api/landlock.html), [Linux seccomp](https://docs.kernel.org/userspace-api/seccomp_filter.html), and [Unix SO_PEERCRED](https://man7.org/linux/man-pages/man7/unix.7.html). Local verification is the evidence for the tested restrictions; these references do not certify deployment.

## Operator definition editing

The optional TCP console trusts reachable LAN users as operators. It checks the
Host and exact write Origin and refuses cross-site browser requests. Per-user
authentication remains unavailable. Agent UIDs cannot access operator endpoints
through the Unix listener; their TCP egress remains denied. Definitions cannot
contain grants, credentials or commands. New identities have zero grants and
existing policy is preserved. Private catalog storage, strict validation,
content revisions and atomic publication prevent partial/stale definition writes.
See [ADR 008](../09-architecture-decisions/008-operator-agent-definitions.md).

## Local response length

Local generation and aggregate token ceilings are optional and unset in the six source definitions. Concision is requested as presentation guidance. Finite input, transport and history envelopes remain enforced alongside exact grants, deadlines, model/tool counts and shared admission. Provider-truncated responses remain explicitly incomplete. Source defaults do not replace operator-managed active or draft token settings during promotion.
