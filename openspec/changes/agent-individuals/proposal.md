<!-- pdac-scope: cited -->
<!-- pdac:cite id="FR-AGENT-INDIVIDUAL-CATALOG" digest="sha256:17e00defe98cbc9907d47d49b0e308fb26c2a84ec9d2fe3f3165c96cd9b55afc" -->
<!-- pdac:cite id="UC-MANAGE-AGENT-INDIVIDUAL" digest="sha256:5312f82065419aab6f3ca465566be1310298a8e2b8f9a6bd68883060322b19f4" -->

## Why

The owner needs multiple named individuals of the same species, with editable personality and a durable catalog. Existing names conflate species, identity and deployment. Tracker: Herd #47; repository juangcarmona/herd, ID 1491140602. Owner approval is recorded in CHG-AGENT-INDIVIDUALS.

## What Changes

Introduce species and immutable profile versions, snapshot individual presentation in revision-bound drafts, and replace JSON catalog writes with transactional SQLite. Keep stable IDs, exact source grants and separate supervised activation. Add console creation/editing, profile publication and safe archive/restore. Display names and species portraits must not select authenticated principals.

## Capabilities

### New Capabilities

- `agent-individuals`: manage species, versioned starting profiles and named individuals with preserved identity and safe archival.

### Modified Capabilities

None.

## Impact

AgentCatalog, its private persistence, operator routes, agent presentation and definition editor. Existing JSON remains a recovery source; the adjacent database becomes authoritative after successful migration. Source manifests, policy, conversations and inference configuration are preserved. No production activation is part of this source delivery.
