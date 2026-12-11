---
id: FR-AUTHENTICATED-DELEGATION
type: functional-requirement
title: Authenticated specialist request
status: draft
derived-from:
- UC-COLLABORATIVE-INVESTIGATION
- BR-COMMUNICATION-AUTHORITY
verification:
- scenario: A forged sender, ungranted resource or changed idempotency payload is
    rejected without unauthorized adapter invocation.
---

## Requirement

The product MUST deliver Hawk’s authenticated, authorized request to Spider and retain Spider’s structured scoped result with evidence references.

## Rationale

Deliver an independently testable operational outcome.
