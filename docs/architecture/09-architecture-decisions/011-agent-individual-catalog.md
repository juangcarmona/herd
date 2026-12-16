<!-- pdac-scope: cited -->
<!-- pdac:cite id="FR-AGENT-INDIVIDUAL-CATALOG" digest="sha256:17e00defe98cbc9907d47d49b0e308fb26c2a84ec9d2fe3f3165c96cd9b55afc" -->
<!-- pdac:cite id="UC-MANAGE-AGENT-INDIVIDUAL" digest="sha256:5312f82065419aab6f3ca465566be1310298a8e2b8f9a6bd68883060322b19f4" -->

# ADR 011: Named animal individuals and a SQLite operator catalog

- Status: accepted for the owner-approved source increment; production promotion is separate
- Date: 2026-12-16

## Context

The owner requested several named animals of the same species, personality and catalog CRUD. AgentCatalog currently combines an immutable name, source definition and desired container identity in private JSON. The existing collaboration store already uses SQLite.

## Decision

Separate species presentation, versioned starting profiles, individual identity and bounded execution. Store species, profiles, drafts, active deployments and archived IDs in a private transactional SQLite catalog. Existing .json configuration paths use an adjacent .db; the original JSON is read only for first migration and retained unchanged for recovery. Validate before committing an import. An established database is authoritative; corruption and unsupported versions never fall back to stale JSON. Reject stale cross-process writers with a database generation.

Save optional persona metadata in revision-bound AgentDocument snapshots. Profile selection copies a starting point and records its exact version; species voice is also snapshotted. Display names can change; authenticated IDs cannot. Activated instructions include only the activated persona, and portrait lookup uses species. Neither presentation nor profiles grant permissions or share state.

Keep source policy, UID/port allocations, compatibility applications, conversation history and inference infrastructure unchanged. New identities retain zero grants. Saving and profile publication do not restart containers. Archival keeps undeployed individual IDs and data; deployed or pending agents require a separate supervised retirement journey.

## Alternatives

Keeping JSON is the smallest storage option, but versioned profiles and lifecycle state benefit from atomic multi-record updates and schema ownership. SQLite reuses an existing runtime dependency and fits the single-gateway deployment. A new PostgreSQL service would add operations without a current multi-writer or availability requirement. Moving unrelated history stores is unnecessary for this increment.

## Consequences

Back up the complete private control directory before separately authorized promotion. A coherent backup or rollback requires stopping the runtime. Returning to the old binary requires its matching JSON/runtime backup; pre-migration JSON does not contain later catalog edits. This does not claim per-user access control, distributed persistence, hot agent provisioning, live retirement or production activation.
