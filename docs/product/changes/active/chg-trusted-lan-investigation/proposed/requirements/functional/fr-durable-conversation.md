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

The product MUST retain accepted public conversation messages, delegation state and bounded results outside the browser, recover the same ordered history after browser reload and service restart without replaying work, and distinguish synthetic, cached, observed and unknown evidence. Persistence is private operator-owned product state; raw prompts/model reasoning MUST NOT enter gateway telemetry or Git. Admission at the configured retention/capacity bound MUST fail visibly rather than silently deleting accepted history.

## Rationale

Deliver an independently testable operational outcome.
