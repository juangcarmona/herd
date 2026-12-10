---
id: FR-CANCEL-COLLABORATION
type: functional-requirement
title: Cancel collaborative work
status: draft
derived-from:
- UC-CANCEL-INVESTIGATION
verification:
- scenario: Cancellation while waiting prevents a queued child request and retains
    a cancelled or explicitly uncertain result.
---

## Requirement

The product MUST authorize cancellation and stop new child work while retaining consumed budgets and any uncertain upstream execution state.

## Rationale

Deliver an independently testable operational outcome.
