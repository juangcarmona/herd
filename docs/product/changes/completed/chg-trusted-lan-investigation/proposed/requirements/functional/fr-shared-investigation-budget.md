---
id: FR-SHARED-INVESTIGATION-BUDGET
type: functional-requirement
title: Shared investigation budget
status: draft
derived-from:
- UC-COLLABORATIVE-INVESTIGATION
- BR-DELEGATION-BUDGET
verification:
- scenario: Recursive requests terminate at the configured depth; child usage does
    not create fresh parent allowance.
---

## Requirement

The product MUST terminate the complete delegation tree when its shared budget or deadline is exhausted.

## Rationale

Deliver an independently testable operational outcome.
