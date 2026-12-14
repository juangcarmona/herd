<!-- pdac-scope: cited -->

## Context

The owner chose a read-only trusted-LAN prototype with no per-user confidentiality claim. Per-user OIDC is deferred. Applied canonical rules require kernel identity, independent exact grants, bounded executions and shared inference admission. Current JSON run state is durable; browser query content is not a conversation store.

## Goals / Non-Goals

Deliver one complete connectivity journey and preserve policy/isolation. Do not introduce a second orchestration framework, unrestricted group chat, real repairs, remote runtime deployments or live grant expansion. No fourteen-page UI scaffold.

## Candidate structure and state ownership

[ADR 010](../../../../docs/architecture/09-architecture-decisions/010-trusted-lan-investigation.md)
records the alternatives and the implemented candidate: embedded SQLite in the
existing control plane, an authenticated inbox loop in each existing AgentHost,
and the current operator UI. The synthetic process/browser journey and independent review are recorded in docs/engineering/investigation-verification.md; live qualification remains separate.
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

## Candidate transport/API boundary

Operator routes are under `/operator/conversations` on the existing explicit
trusted-LAN listener: list history, create one question-bound investigation,
read its current revision and cancel active work. A separate directory route
reports specialists and effective scope. They retain strict parsing, body/rate bounds,
Host/origin checks and the absence of CORS; agent UDS calls cannot use them.
Creation fixes participant names on the server for this prototype; a model cannot
add members. Accept returns a stable conversation/task identity only after commit.
Operator idempotency binds the shared trusted operator command key and question; no user-supplied identity establishes a principal.

Agent routes under `/collaboration` are available only on kernel-authenticated
UDS: filtered directory, claim own inbox, request the single permitted child,
inspect an authorized result, submit current-claim result and receive cancellation
state. These endpoints are part of the implementation candidate and await process qualification. No body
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
Render question, progress and evidence as literal text. Never interpret returned evidence as instructions.

## Synthetic test authority and limits

The test fixture uses temporary UIDs/state and a deterministic adapter, not live
operator configuration. Communication allows exactly:
`(hawk, spider, connectivity.investigate, network.routes.read, bastion, routes)`.
Spider independently requests and receives exactly
`(network.routes.read, bastion, routes)`; wildcard or another capability, node or
resource is denied even if Spider has a broader unrelated grant. Hawk may discover
only this permitted recipient/scope. Suricata appears in operator discovery but is
not a delegation participant. Spider cannot call Hawk or delegate to another agent.
Removing either communication or recipient authority denies pending/new work.

The candidate fixture profile has a 120-second root deadline, at most four model
attempts, six infrastructure reads, one delegated child, depth one, one retry within
those same totals and 200,000 reserved tokens. Each child also obeys its own tighter
existing limits. Per-conversation capacity is 32 public messages of at most 4 KiB;
store capacity is 100 conversations and pending-work capacity eight. Reserve terminal
record capacity before admitting work; reject new acceptance visibly at capacity.
These are test/initial engineering limits, not measured performance or
approval to change live budgets. The implementation must exercise them through
configuration rather than hardcoding special test-only checks.

Availability comes from authenticated worker heartbeats/claims with a configured
freshness bound (fixture: 15 seconds), the per-agent work gate and current
admission state. Distinguish available, busy, offline and unknown; discovery never
promises that a later claim will succeed. Bounded polling (fixture: one
second) and retries obey the parent deadline and do not invoke inference while idle.

## State transitions and failure ownership

A conversation is an ordered retained container. Each investigation task moves
from accepted to running/waiting-child, then completed, denied, failed, cancelled,
expired, budget-exceeded or uncertain. Terminal states do not reopen. One
transaction resolves a result/cancel race: a committed terminal result is retained;
an earlier cancellation denies late completion without turning cancellation into
success. Same-content create/delegate retries return the retained state; conflicting
content under the key fails without a new attempt.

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

## Compatibility and verification gates

The owner-approved CHG-TRUSTED-LAN-INVESTIGATION was applied through native
ProductShape. Its completed record retains the nineteen additions now materialized
in the canonical model. The broader future draft references those canonical IDs;
it remains unapproved. The narrow citations below bind the applied artifacts.
Owner integration, running-candidate verification and deployment remain separate.

The implementation candidate retains the current assessment endpoint, compatibility
projects, JSON ledger/catalog, operator definition editor and independent grants.
It adds a private schema-version-1 SQLite database at
`collaboration/investigations.db` under gateway state. The store uses a 0700 parent,
0600 database, DELETE journal mode, FULL synchronous commits and an integrity check;
existing JSON state and browser query text are not imported.

The exact dependency is `Microsoft.Data.Sqlite` 10.0.16 with `SQLitePCLRaw` 2.1.14
and native SQLite 3.54. The existing MAF version is preserved. These dependency
identities describe the candidate; compatibility, native loading, recovery and
private state behavior must be tied to the verification receipt before acceptance.
Live grants, real-model qualification, deployment and serving retain separate gates.

## Canonical security baseline

<!-- pdac:cite id="BR-KERNEL-IDENTITY" digest="sha256:401c53202b45395785dd533a7d3a5a309b9b439efe8b5e5cba16abbd27fa86bc" -->
<!-- pdac:cite id="BR-EXACT-GRANTS" digest="sha256:3c591f61727c3379805e3ed2c9b40294d3c17fca58a5dbb226f5209d42ce3fe8" -->
<!-- pdac:cite id="BR-BOUNDED-EXECUTION" digest="sha256:396fefadab6ad5d5b4e12c0746db5cfa60fc2043d270d5ab90beb49457684c5d" -->
<!-- pdac:cite id="BR-INFERENCE-ADMISSION" digest="sha256:329effd18bccd4239d284eaf4b0e03a39105586517cc8d744d3895f4ae66d383" -->
<!-- pdac:cite id="CON-NO-REAL-MUTATION" digest="sha256:f439a5bf35c47e753e7f50f7992751536f82473a48bbfa88ea2f5736b87f0b55" -->
<!-- pdac:cite id="CON-TRUSTED-LAN-BASELINE" digest="sha256:ae421f6e31b55f441012cb43451862d43e583eedc0e6c2ad1debf0efa7e1c068" -->

## Applied narrow product contract

<!-- pdac:cite id="BR-COMMUNICATION-AUTHORITY" digest="sha256:9ce561207f4227f8633df964ca877a01f5a3463dc2b7bcf9d66e48031d246e73" -->
<!-- pdac:cite id="BR-DELEGATION-BUDGET" digest="sha256:39663cb016cec81260079fc237e8f7b7ef9b4a0c6e0af72e58692d6695fc18f7" -->
<!-- pdac:cite id="BR-DURABLE-EXCHANGE" digest="sha256:d9365f1709c1c518f021c3122120f0d304afd8c5f608b5562577fe68caf0495a" -->
<!-- pdac:cite id="BR-HUMAN-CONTROL" digest="sha256:b753c69faca2282592dfc6e0764451e0f4fcbccd7cda5e792d1f156274bea1e7" -->
<!-- pdac:cite id="UC-COLLABORATIVE-INVESTIGATION" digest="sha256:3d1df3468390fe429999ed4e8312db58a2170183138192724f987f234f7fbfa2" -->
<!-- pdac:cite id="UC-CANCEL-INVESTIGATION" digest="sha256:b1f2ddfc2e62d207f09ff851dcf89640b88c75c165394195b2260ec9d6194390" -->
<!-- pdac:cite id="FR-AGENT-DIRECTORY" digest="sha256:bd816a528597b01518382bf205a0b7e53722781a9e1e076d13752ad834a10e52" -->
<!-- pdac:cite id="FR-AUTHENTICATED-DELEGATION" digest="sha256:7c64b754fc414be4f5ae07e8c7989f9711ec071b135f80cd797c7e5c005bea29" -->
<!-- pdac:cite id="FR-DURABLE-CONVERSATION" digest="sha256:b9f9b4efd7f36136111de599a3ba01cc3bcb1143c67b870e7546f1d72e877c55" -->
<!-- pdac:cite id="FR-SHARED-INVESTIGATION-BUDGET" digest="sha256:5aa678e7f5161b2491096ebeba4a57ce356a0704593b0b57f7be5223768264c5" -->
<!-- pdac:cite id="FR-CANCEL-COLLABORATION" digest="sha256:47e2f41d0e20774a81f2d51f2c6979e3b67ddcb12e13c1e8d295f0615d7af01d" -->

## Token policy update

CHG-SOFT-RESPONSE-LENGTH supersedes the mandatory token allowance in this historical implementation. Local token ceilings are now optional; finite model/tool counts, deadlines, cancellation and authorization remain enforced. The original delivery evidence above describes its original revision.
