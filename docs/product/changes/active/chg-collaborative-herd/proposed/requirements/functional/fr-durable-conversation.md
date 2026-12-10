---
id: FR-DURABLE-CONVERSATION
type: functional-requirement
title: Inspectable durable conversation
status: draft
derived-from:
- UC-COLLABORATIVE-INVESTIGATION
- BR-DURABLE-EXCHANGE
verification:
- scenario: Reload after completion reconstructs the same ordered public messages
    and evidence references without replaying tools.
---

## Requirement

The product MUST retain conversation messages, delegation state and results, recover them after reload and distinguish synthetic observations.

## Rationale

Deliver an independently testable operational outcome.
