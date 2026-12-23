---
id: CHG-AGENT-MEMORY-CONTINUITY
type: product-change
title: Continue agent work through scoped Yaker memory and exact handoffs
status: draft
base-revision: 2d2868d383b692dfa4b99de2aa45ffb48a0047a8
operations:
  add:
  - UC-CONTINUE-AGENT-WORK
  - FR-AGENT-MEMORY-CONTINUITY
  modify: []
  remove: []
---

## Problem

Continue authorized work across agent/session/model changes without storing operational handoff notes in source repositories. The current release does not establish this complete outcome.

## Intended Product Outcome

Continue authorized work across agent/session/model changes without storing operational handoff notes in source repositories.

## Rationale

Deliver a complete, verifiable user journey while keeping ownership and current authority explicit.

## Affected Product Areas

See the proposed use case and requirement. Tracking: <https://github.com/juangcarmona/herd/issues/81>.

## Open Questions

- Agree principal binding, retention, handoff completeness and accepted-decision authority with Yaker.

## Product Acceptance

- Use private agent/instance/session spaces and explicitly shared finite handoffs; retrieve every pinned revision directly.
- Keep topic hints, source evidence, accepted decisions and execution authority distinct.
- Expired, withdrawn, revoked or incomplete memory cannot silently become context; an acknowledgement never executes pending work.
- Prove restart continuity with two sessions and no content in telemetry.

## Out of Scope

Implicit product apply, runtime activation, expanded grants and unrelated module rewrites. This change records proposed behavior; tests of earlier slices do not qualify the new scope.
