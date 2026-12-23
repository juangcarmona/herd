---
id: FR-AGENT-MEMORY-CONTINUITY
type: functional-requirement
title: Continue agent work through scoped Yaker memory and exact handoffs
status: draft
derived-from:
- UC-CONTINUE-AGENT-WORK
verification:
- id: CASE-1
  scenario: Use private agent/instance/session spaces and explicitly shared finite handoffs; retrieve every pinned
    revision directly.
- id: CASE-2
  scenario: Keep topic hints, source evidence, accepted decisions and execution authority distinct.
- id: CASE-3
  scenario: Expired, withdrawn, revoked or incomplete memory cannot silently become context; an acknowledgement
    never executes pending work.
- id: CASE-4
  scenario: Prove restart continuity with two sessions and no content in telemetry.
---

## Requirement

Herd MUST use authorized Yaker memory scopes for operational continuity and exact direct retrieval for sealed handoffs. It MUST withhold incomplete, expired, withdrawn or revoked context and keep acceptance, receipt and execution authority distinct. Memory MUST NOT grant capabilities, replace current source permissions or cause pending work to execute on receipt.

## Rationale

Continue authorized work across agent/session/model changes without storing operational handoff notes in source repositories.
