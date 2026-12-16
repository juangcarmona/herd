<!-- pdac-scope: cited -->
<!-- pdac:cite id="FR-AGENT-INDIVIDUAL-CATALOG" digest="sha256:17e00defe98cbc9907d47d49b0e308fb26c2a84ec9d2fe3f3165c96cd9b55afc" -->
<!-- pdac:cite id="UC-MANAGE-AGENT-INDIVIDUAL" digest="sha256:5312f82065419aab6f3ca465566be1310298a8e2b8f9a6bd68883060322b19f4" -->

## Context

The current gateway owns one trusted-LAN catalog and exact kernel-authenticated identities. AppHost reads the same desired deployment state at startup. Existing collaborative investigations already use Microsoft.Data.Sqlite. The new catalog does not change public authentication boundaries.

## Goals / Non-Goals

Support named same-species individuals, stable identity, mutable presentation, versioned starting definitions, safe archival and restart durability. Preserve independently granted source authority and existing deployment slots. Production activation, live retirement, hard history deletion, per-user confidentiality, hot container allocation and channel delivery are outside this increment.

## Decisions

Use normalized SQLite tables for active deployments, drafts, species, immutable profile versions and archived IDs. The configured JSON path resolves to an adjacent .db; .db paths work directly. Import only before a valid database exists and validate all legacy content before committing. Retain the original JSON unchanged; corrupt/unsupported databases fail closed without fallback. Private file permissions, full synchronization and transactions protect product state. A persistent generation rejects stale cross-process writers.

Add optional persona metadata to AgentDocument without changing existing document digests. Save display name, species, exact starting profile version, individual personality and a snapshot of species voice with each draft. Activation copies this snapshot; runtime instructions receive the activated snapshot. Profile selection copies a starting definition and records its origin; individual customizations remain independent. Later profile/species edits never rewrite individuals.

Keep stable IDs in manifests, policy, dispatch, history and routes. Use display names only for labels and species only for portraits. A newly activated identity still receives zero grants. Archival is a soft lifecycle transition for undeployed, non-pending individuals only. Retiring a deployed agent requires a separate supervised flow that can reconcile routines, conversations and revocation; the console reports this prerequisite.

## Risks / Trade-offs

The catalog remains owned by a single gateway with existing private-LAN operator trust. Catalog identity allocation retains its finite existing deployment capacity. SQLite replaces catalog persistence only; conversations and execution history stay in their existing stores. Legacy JSON is a pre-migration recovery source, not a live synchronization channel. An established DB cannot be discarded without losing later catalog edits.

## Migration Plan

Qualify import against private fixtures, preserving active UID/port allocations and exact source policy. Back up the entire private control directory before a separately authorized promotion. Stop Herd before a coherent DB backup/rollback. Restoring an old binary requires the matching JSON and runtime backup; the retained pre-migration JSON excludes post-migration edits.

## Verification

Platform tests cover two same-species identities, mutable names/personality, no implied grants, immutable profile versions, stale writes, archive/restore, durable import and unsupported-schema rejection. Process tests cover operator-only API access and CSRF/UDS denial. Browser journeys exercise real editor creation, reload, profile selection, archival, recovery and responsive themes against owned fake-inference fixtures.
