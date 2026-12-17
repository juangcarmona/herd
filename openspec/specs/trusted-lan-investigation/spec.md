<!-- pdac-scope: cited -->

# trusted-lan-investigation Specification

## Purpose
Provide one durable, read-only Hawk-to-Spider connectivity investigation under authenticated exact policy, shared limits and operator cancellation.

## Requirements

### Requirement: One durable trusted-LAN investigation
The candidate SHALL provide one complete operator journey: discover Suricata, Hawk
and Spider; create a durable conversation with Hawk; submit a connectivity question;
observe Hawk discover authorized Spider availability; send one correlated request;
execute Spider's independently granted read; return structured evidence; synthesize
with Hawk; display public progress; terminate; reload retained history; and cancel
eligible active work. The owner-approved CHG-TRUSTED-LAN-INVESTIGATION has been applied through native
ProductShape, materializing nineteen canonical artifacts. Implementation evidence SHALL be recorded separately from product approval;
docs/engineering/investigation-verification.md records the synthetic qualification,
and docs/engineering/delivery-completion.md records owner integration and acceptance. No Council, generalized mission or per-user confidentiality is claimed.

#### Scenario: Complete the synthetic journey
- **GIVEN** isolated Hawk and Spider with the exact temporary test grants and fake inference
- **WHEN** the trusted-LAN operator starts one synthetic connectivity investigation
- **THEN** the actual candidate shows accepted work, Hawk's request, Spider's structured evidence and Hawk's supported synthesis in retained order
- **AND** synthetic/cached/unknown evidence and measured or unknown usage are explicit
- **AND** the task reaches a finite terminal state within its shared limits

### Requirement: Independent authenticated communication
The candidate SHALL derive agent identity from kernel UDS credentials and enforce
exact sender/recipient/intent/capability/node/resource policy plus the recipient's
own grants. It SHALL retain the existing TCP operator/UDS agent separation and
Host/origin/strict-body protections. The fixed prototype membership cannot be
changed by model output, definitions or an arbitrary request body.

#### Scenario: Deny forged or broadened delegation
- **WHEN** a caller supplies another sender, chooses another recipient, substitutes scope or uses an unknown UID
- **THEN** the request fails before inbox acceptance or adapter invocation
- **AND** inaccessible conversation content is not returned

#### Scenario: Prevent the recipient from becoming a confused deputy
- **GIVEN** Hawk may request only Spider's network.routes.read for bastion/routes
- **AND** Spider has another unrelated grant
- **WHEN** delegated work asks Spider to use that broader grant
- **THEN** the child-scoped authorization denies it without calling that adapter
- **AND** stripping the parent binding or requesting an unparented run while the child claim is active cannot escape that scope

#### Scenario: Revoke authority before dispatch or read
- **WHEN** communication or recipient policy is removed after a task is accepted
- **THEN** pending/new dispatch and reads are denied against current policy
- **AND** no historical successful observation is rewritten as current authority

### Requirement: Bounded authorized directory
The candidate SHALL separate requested capabilities, effective communication scope
and fresh worker availability. Operator discovery may show all three specialists;
Hawk's directory projection SHALL expose only authorized Spider scope. Neither
projection may expose instructions, endpoints, credentials, policy files or other
conversation content.

#### Scenario: Availability becomes unknown or busy
- **WHEN** an authenticated heartbeat is absent/stale or the recipient's work gate is occupied
- **THEN** the directory reports the corresponding unknown/offline or busy state
- **AND** it does not invent readiness from a configured port or manifest

### Requirement: Durable acceptance and content-bound replay
The candidate SHALL commit accepted public input, dispatch intent, idempotency
binding and ordered state before acknowledging acceptance. It SHALL retain bounded
private product content outside telemetry and Git. Reload is a read, not execution.

#### Scenario: Reload and gateway restart preserve history
- **GIVEN** an investigation has completed or reached another terminal state
- **WHEN** the browser reloads and the gateway process restarts
- **THEN** the same public history, terminal state and bounded evidence are returned
- **AND** no model or adapter operation is repeated

#### Scenario: Duplicate command and conflicting command
- **WHEN** the same principal/conversation/key is submitted with identical canonical content
- **THEN** the existing task and state are returned without another dispatch
- **WHEN** the same key is submitted with changed content
- **THEN** a conflict is returned without new work or budget

#### Scenario: Persistence or capacity fails
- **WHEN** commit fails, state is corrupt/unsupported, or configured storage/message/queue capacity is exhausted
- **THEN** new acceptance fails visibly before an effect can be admitted
- **AND** previously accepted history and reserved terminal record capacity remain intact

### Requirement: Shared finite parent allowance
The candidate SHALL reserve one durable parent allowance for all model attempts,
infrastructure reads, retries, time, child count and depth, plus any explicitly configured token ceilings. Children
SHALL obey remaining parent allowance and their own tighter limits. Failed/unknown
attempts cannot create fresh budget. The prototype permits only one Hawk-to-Spider
hop; idle polling and waiting SHALL hold no inference admission slot.

#### Scenario: Aggregate limit refuses the next effect
- **WHEN** any shared model/tool/token/retry/child/depth limit or root deadline is reached
- **THEN** no further effect begins and a budget-exceeded or expired terminal state is retained
- **AND** same-key replay, child restart or a new per-agent run cannot reset the parent

#### Scenario: Single inference slot remains usable by Spider
- **GIVEN** Hawk has committed a child request and is waiting
- **WHEN** Spider becomes ready to call the fake upstream
- **THEN** Spider acquires the shared inference slot within the remaining root budget
- **AND** observed upstream concurrency never exceeds the configured shared limit

#### Scenario: Missing usage remains conservative
- **WHEN** usage or the outcome of an admitted attempt is unavailable
- **THEN** its reservation remains consumed and usage is explicitly unknown
- **AND** another task cannot spend that allowance again

### Requirement: Backend cancellation and uncertain-effect recovery
The candidate SHALL authorize cancellation through the trusted operator boundary,
serialize it against admission/result commits, prevent new work after cancellation,
and preserve consumed allowance. Restart, expired claims or HTTP disconnects do
not establish that an admitted effect stopped. Existing inference quarantine is
preserved and cannot be cleared by a participant or conversation API.

#### Scenario: Cancel queued or active work
- **WHEN** the operator cancels while a child waits or an attempt is active
- **THEN** no child/model/tool admission occurs after the cancellation commit
- **AND** the retained result is cancelled or explicitly uncertain, with consumed usage/reservations
- **AND** reload does not restart the task

#### Scenario: Result races cancellation or expiry
- **WHEN** a result arrives after a cancellation/expiry committed or from an old claim
- **THEN** it cannot turn that task into success or reopen work
- **AND** any retained late observation is clearly marked and does not replenish budget

#### Scenario: Interrupt the transaction-to-effect boundary
- **WHEN** a process dies before acceptance commit
- **THEN** no accepted task or effect is reported
- **WHEN** it dies after a durable attempt reservation and a possible effect but before a result
- **THEN** recovery retains uncertainty without blindly dispatching the effect again
- **AND** any inference quarantine survives gateway restart

### Requirement: Candidate evidence and compatibility
The change SHALL preserve existing single-agent APIs, definition editing, JSON
state/catalog, compatibility assemblies and isolation. New SQLite dependency/native
assets, migration and private backup/restore behavior SHALL be qualified before
implementation acceptance. Test grants are temporary fixtures, never live policy.

#### Scenario: Verify the actual candidate surface
- **WHEN** the implemented candidate is evaluated in desktop/mobile light/dark layouts
- **THEN** the browser journey demonstrates discovery, real delegation progress, bounded evidence, reload and cancellation
- **AND** scripts, keyboard/focus behavior, literal safe rendering and failures/recovery are checked
- **AND** retained evidence binds the source revision, scenario, fixture classification, checks and review
- **AND** historical screenshots, fabricated traces and real-model/deployment claims cannot substitute


## Canonical security baseline

<!-- pdac:cite id="BR-KERNEL-IDENTITY" digest="sha256:401c53202b45395785dd533a7d3a5a309b9b439efe8b5e5cba16abbd27fa86bc" -->
<!-- pdac:cite id="BR-EXACT-GRANTS" digest="sha256:3c591f61727c3379805e3ed2c9b40294d3c17fca58a5dbb226f5209d42ce3fe8" -->
<!-- pdac:cite id="BR-BOUNDED-EXECUTION" digest="sha256:396fefadab6ad5d5b4e12c0746db5cfa60fc2043d270d5ab90beb49457684c5d" -->
<!-- pdac:cite id="BR-INFERENCE-ADMISSION" digest="sha256:329effd18bccd4239d284eaf4b0e03a39105586517cc8d744d3895f4ae66d383" -->
<!-- pdac:cite id="CON-NO-REAL-MUTATION" digest="sha256:2ea91f19a423f6298c1891bbb634204b5d14946fca0eb12b1b8c28981c72a6c4" -->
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

The later owner-approved conditional-maintenance exception is defined in
CHG-CONDITIONAL-MAINTENANCE and [ADR 012](../../../docs/architecture/09-architecture-decisions/012-conditional-maintenance.md). It does not grant this document's engineering or read-only collaboration workflow any cleanup authority.
