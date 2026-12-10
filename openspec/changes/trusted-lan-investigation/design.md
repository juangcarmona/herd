<!-- pdac-scope: cited -->

## Context

The owner chose a read-only trusted-LAN prototype with no per-user confidentiality claim. Per-user OIDC is deferred. Applied canonical rules require kernel identity, independent exact grants, bounded executions and shared inference admission. Current JSON run state is durable; browser query content is not a conversation store.

## Goals / Non-Goals

Deliver one complete connectivity journey and preserve policy/isolation. Do not introduce a second orchestration framework, unrestricted group chat, real repairs, remote runtime deployments or live grant expansion. No fourteen-page UI scaffold.

## Proposed structure and state ownership

[ADR 010](../../../docs/architecture/09-architecture-decisions/010-trusted-lan-investigation.md)
compares the alternatives and proposes embedded SQLite in the existing control
plane, an authenticated inbox loop in each existing AgentHost, and the current
operator UI. These choices are proposed for this slice, not installed behavior.
No broker, direct agent TCP link, additional orchestration framework or React
migration is required. Existing JSON state and isolation remain intact.

| Owner | Responsibility and contract |
| --- | --- |
| Conversation coordinator | Own accepted public commands, membership, ordered history, terminal outcomes and transactional cancellation |
| Communication policy | Own independent exact discovery/delegation tuples; derive UDS agent identity; constrain recipient authority to the admitted requested scope |
| Investigation ledger | Own parent limits and durable nonrefundable attempt reservations; combine with existing per-agent limits without granting fresh child allowance |
| Durable outbox/inbox | Persist accepted task intent, bounded claims, content identity and result disposition; retain uncertain effects rather than replay |
| AgentHost worker | Poll its own inbox over UDS, share the assessment work gate, invoke supported MAF tools and return typed bounded results |
| Existing gateway/admission | Enforce actual infrastructure grants and per-run budgets; retain shared inference slot/quarantine semantics |
| Operator console | Display one trusted-LAN conversation, progress/evidence, reload and backend-authorized cancellation |

## Proposed transport/API boundary

Operator routes are under `/operator/conversations` on the existing explicit
trusted-LAN listener: create, append an investigation command, read history with
a revision cursor and cancel work. They retain strict parsing, body/rate bounds,
Host/origin checks and the absence of CORS; agent UDS calls cannot use them.
Creation fixes participant names on the server for this prototype; a model cannot
add members. Accept returns a stable conversation/task identity only after commit.
Operator idempotency is scoped to the shared trusted operator principal, conversation
and canonical input; no user-supplied identity establishes a principal.

Agent routes under `/collaboration` are available only on kernel-authenticated
UDS: filtered directory, claim own inbox, request the single permitted child,
inspect an authorized result, submit current-claim result and receive cancellation
state. Route/body names remain proposed contracts, not existing endpoints. No body
may select a sender, arbitrary URL, file path, shell or policy override. Unknown,
duplicate or malformed JSON fields fail; inaccessible conversations reveal no
history. Conversation IDs, parent/task IDs, expiry and policy scope are checked
against server records on every operation. A result cannot choose its audience.

The immutable envelope binds server-derived sender, fixed recipient, intent,
conversation, parent/task IDs, admitted scope, stable content hash and server
expiry. Typed results contain outcome, bounded summary, evidence references with
source/timestamp/freshness/classification, usage with unknown explicitly possible,
and denied/missing observations. Public conversation content is private product
state; raw prompts/model reasoning stay out of telemetry, Git and evidence reports.
Sanitize rendered Markdown and never interpret returned evidence as instructions.

## Proposed synthetic test authority and limits

The test fixture uses temporary UIDs/state and a deterministic adapter, not live
operator configuration. Communication allows exactly:
`(hawk, spider, connectivity.investigate, network.routes.read, bastion, routes)`.
Spider independently requests and receives exactly
`(network.routes.read, bastion, routes)`; wildcard or another capability, node or
resource is denied even if Spider has a broader unrelated grant. Hawk may discover
only this permitted recipient/scope. Suricata appears in operator discovery but is
not a delegation participant. Spider cannot call Hawk or delegate to another agent.
Removing either communication or recipient authority denies pending/new work.

The proposed fixture profile has a 120-second root deadline, at most four model
attempts, six infrastructure reads, one delegated child, depth one, one retry within
those same totals and 200,000 reserved tokens. Each child also obeys its own tighter
existing limits. Per-conversation capacity is 32 public messages of at most 4 KiB;
store capacity is 100 conversations and pending-work capacity eight. Reserve terminal
record capacity before admitting work; reject new acceptance visibly at capacity.
These are proposed test/initial engineering limits, not measured performance or
approval to change live budgets. The implementation must exercise them through
configuration rather than hardcoding special test-only checks.

Availability comes from authenticated worker heartbeats/claims with a configured
freshness bound (proposed fixture: 15 seconds), the per-agent work gate and current
admission state. Distinguish available, busy, offline and unknown; discovery never
promises that a later claim will succeed. Bounded polling (proposed fixture: one
second) and retries obey the parent deadline and do not invoke inference while idle.

## State transitions and failure ownership

A conversation is an ordered retained container. Each investigation task moves
from accepted to running/waiting-child, then completed, denied, failed, cancelled,
expired, budget-exceeded or uncertain. Terminal states do not reopen. One
transaction resolves a result/cancel race: a committed terminal result is retained;
an earlier cancellation denies late completion and records the late observation
without turning cancellation into success. Same-content duplicate commands return
the original state; conflicting content under the key fails without a new attempt.

Before every model or infrastructure effect, reserve parent allowance durably,
then pass the existing per-agent ledger/policy check. No refund occurs merely
because a child fails, is cancelled, loses its response or restarts. Report actual
usage when observed and unknown otherwise; never replace reservations with assumed
zero usage. Persisted child attempts that may have reached an effect become
uncertain on restart, not queued again. Accepted intent with no effect admitted
can be claimed only after recovery confirms that state. Expired work never starts.

A task's execution ticket is minted and persisted by the coordinator, binding
kernel principal, current claim, root, scope and reservations. While a delegated
claim is active, `/runs` cannot mint an unparented run for that identity and a
caller cannot remove/change the binding through headers or task IDs. Every model
and capability request resolves the binding server-side; the standalone assessment
API is busy until the common work gate is released. Test both forged scope and
attempts to escape a child by creating a normal run. This must preserve the existing
standalone API for identities without active collaborative work.

Hawk performs initial reasoning, commits one child request and releases each model
admission lease before waiting. Its later synthesis is a bounded continuation of
the same root, not a fresh unrestricted run. A receiver must acquire the common
per-agent gate; a busy receiver cannot start an independent assessment concurrently.
Failed queue admission, storage failure, inference outage and shutdown preserve
finite terminal/uncertain state and never synthesize an unsupported diagnosis.

## Compatibility and preparation gates

CHG-TRUSTED-LAN-INVESTIGATION proposes nineteen artifacts; the canonical model has
not changed. Broad future draft overlap is explicit and must be rebased after an
approved narrow apply. The canonical citations below bind existing security only;
they do not approve the proposed functional IDs. After owner approval and authorized
provider apply, emit genuine citations for the accepted narrow artifacts, rebase
the broad draft, revalidate consumers and obtain owner baseline acceptance before
implementation admission. No pending functional digest is invented here.

Keep the current assessment endpoint, compatibility projects, JSON ledger/catalog,
operator definition editor and independent grant behavior. The proposed new database
has its own schema version, private ownership and backup/recovery point; no legacy
state rewrite or old-browser-text import is needed. Verify exact package/native
asset compatibility when implementing SQLite and preserve the existing MAF version.
Live grants, real-model qualification, deployment and serving retain separate gates.

## Canonical security baseline

<!-- pdac:cite id="BR-KERNEL-IDENTITY" digest="sha256:401c53202b45395785dd533a7d3a5a309b9b439efe8b5e5cba16abbd27fa86bc" -->
<!-- pdac:cite id="BR-EXACT-GRANTS" digest="sha256:3c591f61727c3379805e3ed2c9b40294d3c17fca58a5dbb226f5209d42ce3fe8" -->
<!-- pdac:cite id="BR-BOUNDED-EXECUTION" digest="sha256:396fefadab6ad5d5b4e12c0746db5cfa60fc2043d270d5ab90beb49457684c5d" -->
<!-- pdac:cite id="BR-INFERENCE-ADMISSION" digest="sha256:329effd18bccd4239d284eaf4b0e03a39105586517cc8d744d3895f4ae66d383" -->
<!-- pdac:cite id="CON-NO-REAL-MUTATION" digest="sha256:f439a5bf35c47e753e7f50f7992751536f82473a48bbfa88ea2f5736b87f0b55" -->
<!-- pdac:cite id="CON-TRUSTED-LAN-BASELINE" digest="sha256:ae421f6e31b55f441012cb43451862d43e583eedc0e6c2ad1debf0efa7e1c068" -->
