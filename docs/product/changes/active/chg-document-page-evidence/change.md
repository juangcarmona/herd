---
id: CHG-DOCUMENT-PAGE-EVIDENCE
type: product-change
title: Extract page evidence for menus and scanned invitations
status: draft
base-revision: 2d2868d383b692dfa4b99de2aa45ffb48a0047a8
operations:
  add:
  - UC-EXTRACT-DOCUMENT-PAGE-EVIDENCE
  - FR-DOCUMENT-PAGE-EVIDENCE
  modify: []
  remove: []
---

## Problem

Return bounded, page-attributed evidence that supports the family school-menu and invitation journeys. The current release does not establish this complete outcome.

## Intended Product Outcome

Return bounded, page-attributed evidence that supports the family school-menu and invitation journeys.

## Rationale

Deliver a complete, verifiable user journey while keeping ownership and current authority explicit.

## Affected Product Areas

See the proposed use case and requirement. Tracking: <https://github.com/juangcarmona/herd/issues/80>.

## Open Questions

- Set page/input budgets, total-work limits and layout/date qualification before production enablement.

## Product Acceptance

- Preserve date-to-dish relationships and distinguish page coverage, unreadable content and inference failure.
- Process a multi-page scan in bounded units under a separate admitted purpose; no generic file/network access.
- Return revision/page correlation and uncertainty; DomusMind checks current access, persists permitted derived content and builds citations.
- Keep synopsis generation separate from extraction, indexing and answer evidence.

## Out of Scope

Implicit product apply, runtime activation, expanded grants and unrelated module rewrites. This change records proposed behavior; tests of earlier slices do not qualify the new scope.
