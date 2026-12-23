---
id: UC-EXTRACT-DOCUMENT-PAGE-EVIDENCE
type: use-case
title: Extract page evidence for menus and scanned invitations
status: draft
primary-actor: ACT-HUMAN-OPERATOR
---

## Goal

Return bounded, page-attributed evidence that supports the family school-menu and invitation journeys.

## Trigger

The authorized actor explicitly requests the capability or starts the reviewed workflow.

## Preconditions

The relevant identity, audience, purpose, current revision and operation permissions are valid. Missing product decisions remain unresolved.

## Main Flow

1. Preserve date-to-dish relationships and distinguish page coverage, unreadable content and inference failure.
2. Process a multi-page scan in bounded units under a separate admitted purpose; no generic file/network access.
3. Return revision/page correlation and uncertainty; DomusMind checks current access, persists permitted derived content and builds citations.
4. Keep synopsis generation separate from extraction, indexing and answer evidence.

## Alternative Flows

Clarify an ambiguous target or missing fact. Distinguish unsupported, unavailable, incomplete and denied outcomes.

## Failure Conditions

Recheck current authority before disclosure or effects. Fail without inventing success when a dependency, revision or authorization changes.

## Postconditions

Return the verified outcome and relevant references. Retain bounded recovery metadata without secrets or raw family content in telemetry.
