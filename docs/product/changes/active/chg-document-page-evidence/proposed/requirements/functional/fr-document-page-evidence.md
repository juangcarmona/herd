---
id: FR-DOCUMENT-PAGE-EVIDENCE
type: functional-requirement
title: Extract page evidence for menus and scanned invitations
status: draft
derived-from:
- UC-EXTRACT-DOCUMENT-PAGE-EVIDENCE
verification:
- id: CASE-1
  scenario: Preserve date-to-dish relationships and distinguish page coverage, unreadable content and inference
    failure.
- id: CASE-2
  scenario: Process a multi-page scan in bounded units under a separate admitted purpose; no generic file/network
    access.
- id: CASE-3
  scenario: Return revision/page correlation and uncertainty; DomusMind checks current access, persists permitted
    derived content and builds citations.
- id: CASE-4
  scenario: Keep synopsis generation separate from extraction, indexing and answer evidence.
---

## Requirement

Herd MUST process only explicitly admitted immutable document pages under bounded work budgets and a separately granted purpose. It MUST preserve source/revision/page identity, table/date relationships, coverage and uncertainty in typed results. Generated synopsis text MUST NOT substitute for original evidence. DomusMind retains persistence, current document permissions and final delivery authorization.

## Rationale

Return bounded, page-attributed evidence that supports the family school-menu and invitation journeys.
