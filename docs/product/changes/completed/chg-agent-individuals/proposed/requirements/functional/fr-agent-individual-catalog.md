---
id: FR-AGENT-INDIVIDUAL-CATALOG
type: functional-requirement
title: Durable individually scoped animal catalog
status: active
derived-from:
- UC-MANAGE-AGENT-INDIVIDUAL
verification:
- scenario: "Create two same-species individuals, rename one display name, restart and verify distinct IDs, personalities and zero implicit grants."
- scenario: "Publish a profile revision without changing existing individuals; reject stale saves and unsafe archival."
- scenario: "Import an existing catalog without changing source policy, identity allocation, retained history or the recovery source."
---

## Requirement

Herd MUST durably distinguish animal species, versioned starting profiles, named individuals and bounded executions. Individuals MUST have immutable technical IDs and editable display names and personality. Saving or copying definitions MUST NOT deploy agents or grant permissions. Safe archival MUST preserve identity and history; deployed retirement requires a separate supervised operation.

## Rationale

Operators need several individuals of the same species without conflating presentation, specialization, identity, authority and deployment.
