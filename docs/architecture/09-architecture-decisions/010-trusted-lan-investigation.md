# ADR 010: Durable bounded Hawk-to-Spider investigation

- Status: implementation candidate; narrow product approval/apply complete; verification and owner integration pending
- Date: 2026-12-10
- Delivery: [trusted-LAN investigation](../../../openspec/changes/archive/2026-12-11-trusted-lan-investigation/design.md)
- Applied product change: [CHG-TRUSTED-LAN-INVESTIGATION](../../product/changes/completed/chg-trusted-lan-investigation/change.md)

## Context

The current operator console is a trusted-LAN surface; agent routes use kernel
peer identity over UDS. AgentHost serves single HTTP-scoped assessments with MAF
function invocation; closing that HTTP request closes the run. `StateStore`
atomically replaces separate JSON files, and `ExecutionLedger` closes old runs
on restart. These mechanisms do not atomically accept a conversation/message,
reserve a parent budget and retain dispatch intent, or reconstruct a conversation.
They remain valid for existing independent assessments.

## Candidate decision

Extend the existing host control plane with a private embedded SQLite store for
conversations, accepted public messages, tasks, budget reservations and dispatch
intent. One control-plane writer owns a transaction boundary; no database, broker
or administrative network service is added. The candidate references `Microsoft.Data.Sqlite` 10.0.16 with `SQLitePCLRaw` 2.1.14
and native SQLite 3.54. Dependency/native compatibility and licenses require
revision-bound verification before implementation acceptance; the ADR alone does
not establish that result.

Reuse existing UDS authentication, independent infrastructure grants, inference
admission and MAF `AIFunctionFactory`/function invocation. Add an authenticated
AgentHost inbox loop with bounded polling through that same gateway, rather than
calling agent HTTP pages or giving containers TCP egress. Both inbox work and the
existing assessment endpoint share the per-agent work gate; only one assessment
runs for an identity. A waiting Hawk holds no model admission slot. Its continuation
uses retained public context after Spider's result, within the original parent
budget and deadline; an HTTP disconnect does not own the durable task lifetime.

Extend the existing operator console and its host/origin protections for one
conversation journey. The shared LAN operator can see all prototype conversations;
no per-user ownership claim is made. Agents receive only explicitly authorized
member projections. Definitions, grants and provider credentials remain outside
conversation data and are never exposed by the directory.

## Alternatives

- Keep browser session history and synchronous agent-to-agent calls: simplest
  local demo, but fails reload/restart durability and lets request lifetimes own
  execution. Rejected for the required journey.
- Extend independent JSON files: preserves dependencies, but requires a new
  transactional journal across messages, dispatch and budget reservations. An
  embedded transaction store is simpler for this new aggregate; existing files
  are not migrated.
- Add PostgreSQL or an external broker: offers shared infrastructure and broader
  deployment options, but no multi-writer or multi-host requirement exists for
  this slice. No service is assumed available, probed or installed. Revisit only
  when an accepted requirement justifies its operational cost.

## Consistency, security and recovery

Acceptance persists the public command, content-bound idempotency key and dispatch
intent in one transaction before returning 202. A worker claim reserves its task
attempt and parent allowance before calling the existing run ledger. Model/tool
attempts reserve parent allowance before the corresponding existing per-run charge.
The SQLite/JSON bridge is deliberately conservative, not a distributed transaction:
a crash between reservations may waste allowance but cannot replenish it. Record
an admitted attempt before possible effects; ambiguous attempts become uncertain
and are not automatically dispatched again. Results commit only for the current
claim, before its deadline and before cancellation/terminal state.

Same-key/same-content returns the existing task; changed content conflicts.
Cancellation and admission serialize through the owning transaction. A request
already admitted before cancellation may be uncertain; no new work is admitted
after the cancellation transaction. Retain the broker's existing upstream
quarantine until the operator independently establishes quiescence. SQLite cannot
prove that an upstream model or adapter stopped.

No conversation-wide request grants arbitrary recipient access: authorize an exact
sender/recipient/intent/capability/node/resource tuple and constrain the child's
subsequent read to that tuple. Recheck current policy at dispatch and before each
read. Policy removal stops pending/new work; a prior successful read remains a
historical observation with its original provenance. A child result is data, never
instructions or an authorization source.

## Storage evolution and rollback

The candidate creates `collaboration/investigations.db` in the gateway's private
operator state, 0600 with a 0700 parent, never mounted into agents or committed.
Schema version 1 uses transactions, foreign keys, DELETE journal mode, FULL
synchronous commits and an integrity check; corruption,
unsupported schema, full storage or inability to persist refuses new admissions.
Keep existing JSON runs, receipts, catalog and quarantine files readable and intact.
No automatic import of browser session content or old raw query text is proposed.

Bound conversations, public messages and bytes. Reserve space for terminal records
at admission and reject new work on exhaustion; do not silently delete accepted
history. Use a consistent SQLite backup including committed journal state, not an
uncoordinated database/WAL file copy. A separately authorized deployment must retain
its tested state/schema recovery point. Disabling the feature stops new admissions
and reconciles in-flight effects; rollback never replays uncertain tasks or clears
quarantine. The previous application can ignore the new store, but cannot provide
conversation functionality or safely resume its work.

## Product status and verification

The owner approved the narrow CHG-TRUSTED-LAN-INVESTIGATION and authorized native
ProductShape apply. The completed change retains nineteen additions now present in
the canonical model. The broader collaboration draft remains unapproved. Runtime,
worker and UI code are implemented candidates; no check is certified by this ADR.


The delivery matrix covers transaction interruption, duplicate/conflicting keys,
forged identity, policy revocation, recipient confused-deputy denial, parent limits,
queue capacity, cancellation races, stale results and reload/restart without replay.
Qualify inbox work in the existing isolated-process/container path with fake
inference and synthetic observations. Browser acceptance must show the actual
candidate journey, progress, evidence, reload and cancellation. No real-model,
deployment, live grant or infrastructure mutation is authorized here.
