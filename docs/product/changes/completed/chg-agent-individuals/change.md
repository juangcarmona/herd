---
id: CHG-AGENT-INDIVIDUALS
type: product-change
title: 'Manage named individuals with reusable animal species and profiles'
status: applied
base-revision: '8e1db2073cfb8b8c9f198b99f5378b675287bd30'
operations:
  add:
  - TERM-ANIMAL-SPECIES
  - TERM-AGENT-PROFILE
  - UC-MANAGE-AGENT-INDIVIDUAL
  - FR-AGENT-INDIVIDUAL-CATALOG
  modify: []
  remove: []
---

## Problem

Agent names currently conflate animal species, specialization and deployed identity. The operator cannot manage several named individuals of the same species through a durable individual catalog.

## Intended Product Outcome

Separate species, reusable versioned starting profiles and named individuals. Give operators create/read/update/archive/restore operations, immutable IDs, mutable display names and personality, with independent grants and separate deployment activation.

## Rationale

On 2026-12-16 the owner requested multiple animals of the same species and CRUD backed by a database. After the proposed species/profile/individual/execution model, SQLite catalog migration, independent grants, separate activation and archival were explained, the owner replied “Me gusta. Dale.” This records approval of that bounded proposal and authorization to materialize and implement it locally. It does not claim a native hosting approval, runtime deployment or approval of the broader collaborative society proposal.

## Affected Product Areas

Agent management, presentation and operator definition lifecycle.

## Open Questions

Retiring a currently deployed agent must account for conversations, routine references and provider revocation. This increment supports archival of undeployed individuals and reports the supervised retirement prerequisite for deployed agents.

## Product Acceptance

Create two named individuals sharing a species and starting profile. Change one personality and display name without changing IDs or the other individual. Publish a new profile version without silently updating either individual. Reload/restart, inspect exact grants and archive/restore an undeployed individual. Preserve existing identities and the legacy migration recovery source.

## Out of Scope

Production activation, real inference, new source grants, provider accounts, delivery of email, per-user authentication, automatic memory sharing, hot container creation, hard deletion of history and retirement of an already deployed runtime.
