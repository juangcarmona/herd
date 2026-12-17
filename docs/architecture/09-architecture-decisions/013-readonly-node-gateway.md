# ADR 013 — Isolated read-only node gateway

Status: accepted for the read-only gateway and owner-authorized resident resource queries.
Date: 2026-12-17.

## Authority and boundary

The owner explicitly approved Node Home as the first target, read-only host and
selected runtime observations, a certificate identity per machine, independent
central and node-local permissions, and applying the Product Change before
continuing implementation. `CHG-NODE-RUNTIME-OBSERVATIONS` is applied in this
branch. Human merge accepts that baseline. The owner subsequently explicitly
authorized deployment and live testing ("despleguemos, probemos"). This permits
a supervised read-only Node Home pilot, not fleet rollout or actuation.

<!-- pdac:cite id="FR-NODE-RUNTIME-OBSERVATIONS" digest="sha256:a25a30d09b35fdce7e1f4ae5d135ee8dd246721333aa7c3caf1e677c770f772c" -->

## Decision

Keep Herd's existing kernel-authenticated Unix gateway. Add a disabled-by-default
dedicated mTLS listener on the ControlPlane for node polling and result delivery.
The Rust node initiates both HTTPS calls; it exposes no inbound listener. The
existing operator listener and .NET EdgeRuntime retain their contracts. An exact
`node.inventory.read` / `inventory` grant and manifest capability are required.
Caller arguments are empty. The protected enrollment policy supplies the runtime
selection; model text cannot provide paths, endpoints, commands or identity.

The server validates a client chain against an explicit private trust anchor,
certificate lifetime and an exact SHA-256 certificate-to-node mapping. The node
validates the server chain and hostname against its explicit trust anchor. A
protected policy file is the experiment's revocation authority; missing,
unreadable or invalid policy denies admission. Enrollment mapping is checked
again on HTTP requests and result acceptance so a reused TLS connection does not
preserve a revoked mapping. Node-local exact origin/capability/node/resource
grants and selected runtime IDs are independently checked before sampling and
delivery. Test certificates are disposable fixture identities only.

Use the strict `herd-node-read/1` records in
[`NodeGatewayContracts.cs`](../../../src/Herd.Contracts/NodeGatewayContracts.cs).
The request digest is lowercase SHA-256 over the UTF-8 request object emitted by
Herd, without reformatting; Rust hashes the raw JSON object before parsing it.
Both sides reject duplicate and unknown fields. Limits are 8 KiB per polled
request, 32 KiB per result, 32 selected instances and a two-second request
deadline. These are experimental ceilings to qualify, not a production SLA.

Host evidence comes from bounded local kernel reads. Runtime evidence comes
from an owner-controlled typed projection; the gateway gains no root, shell,
Docker socket or service API access. Missing or stale runtime evidence becomes
explicitly unknown. A separate trusted operator producer inspects only five fixed container names
using a fixed Docker format (ID and state), with no agent input. It has the
operator account's existing Docker authority; the Rust client does not inherit
that authority. Linux Landlock ABI 6 and seccomp restrict the client to its own
credentials, policy/projection, fixed kernel reads and replay writes, deny Unix
sockets, and allow outbound IPv4 TCP only on the gateway port. TLS validates the
server address/identity; Landlock restricts ports, not destination IPs.

## Replay and capacity

Central pending reads are bounded and removed on completion, cancellation or
deadline. Only a currently pending request may receive a result. The node
persists a bounded replay reservation before reading; it prunes reservations only
after their request deadline, when the request itself is already inadmissible.
Restart must preserve reservations. Replays are rejected rather than returning
cached evidence. Gateway receipts for this capability retain no sample payload
and require fresh admission with a new request. No read is automatically retried.

This separate request/result flow does not use or change legacy `EdgeBatch`
retention. Node-read receipts retain a separate fingerprint/deadline journal;
only expired matching reservations may release capacity, after the original
capability deadline. Live, mismatched and legacy reservations remain protected.
The existing 8,192-ID saturation remains fail-closed. The initial supervised
thirty-minute pilot is retained as historical evidence in its runbook.

## Alternatives and consequences

SSH and a general command runner would require broad machine authority. Reusing
the existing local UDS edge transport would conceal a new network identity
boundary. A broker adds another service without a demonstrated need. Outbound
HTTPS polling provides a small independently testable boundary for four intended
machines. A resident Rust client polls with reused TLS connections and a 500 ms
healthy delay; failures use bounded backoff. A separate five-second timer refreshes
Node Home's selected projection. No unattended model run is introduced. Native
execution preserves host root-disk metrics.

Production CA custody, authorized enrollment/recovery operators, certificate
lifetimes and renewal/rotation overlap, file ownership across service accounts,
reconnect/rate behavior, disk failure, clock synchronization and resource use
remain gates for ongoing operation. Pilot certificates expire after seven days;
the node key is generated and retained on Node Home, and the private pilot CA
stays on Bastion. The user manager currently has no linger, so reboot continuity
is not claimed. Replacing a trust anchor requires a reviewed restart;
this experiment implements no external revocation feed or automatic renewal.
Home Assistant remains behind its independent private connectors. Actuation is
future work with separately approved capability contracts.


## Continued resource queries authorized by the owner

After the bounded pilot, the owner explicitly requested usable chat queries for
all four infrastructure nodes. A resident `--connect` client now reuses its TLS
poll agent, reloads protected inputs each cycle, and backs off on failure. The
one-shot modes remain available. User services replace the half-second process
startup timer; ongoing read-only use is no longer limited to thirty minutes.
Central node-read retention uses a separate fingerprint/deadline journal: only
matching reservations after their original capability deadline may be pruned.
Old receipt serialization and all non-node operation reservations remain intact.

AgentHost exposes `ReadNodeInventory(node)` with fixed capability/resource and no
caller-supplied commands, endpoints or runtime IDs. Host-only enrollment permits
an empty runtime selection. Distinct nodes require distinct machine certificates
and exact independent grants. Missing enrollment/access stays explicit.

Bastion has no WireGuard interface. For remote VPN nodes an optional fixed
`systemd-socket-proxyd` relay binds only Node Home's WireGuard address and forwards
encrypted TCP to the existing Bastion listener. It does not terminate TLS or
alter general LAN/VPN routing; the server certificate must include the relay IP
SAN. Remote enrollment remains contingent on actual authenticated installation.
