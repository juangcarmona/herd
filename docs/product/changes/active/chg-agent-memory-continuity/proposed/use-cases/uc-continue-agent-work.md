---
id: UC-CONTINUE-AGENT-WORK
type: use-case
title: Continue agent work through scoped Yaker memory and exact handoffs
status: draft
primary-actor: ACT-SPECIALIZED-AGENT
---

## Goal

Continue authorized work across agent/session/model changes without storing operational handoff notes in source repositories.

## Trigger

The authorized actor explicitly requests the capability or starts the reviewed workflow.

## Preconditions

The relevant identity, audience, purpose, current revision and operation permissions are valid. Missing product decisions remain unresolved.

## Main Flow

1. Use private agent/instance/session spaces and explicitly shared finite handoffs; retrieve every pinned revision directly.
2. Keep topic hints, source evidence, accepted decisions and execution authority distinct.
3. Expired, withdrawn, revoked or incomplete memory cannot silently become context; an acknowledgement never executes pending work.
4. Prove restart continuity with two sessions and no content in telemetry.

## Alternative Flows

Clarify an ambiguous target or missing fact. Distinguish unsupported, unavailable, incomplete and denied outcomes.

## Failure Conditions

Recheck current authority before disclosure or effects. Fail without inventing success when a dependency, revision or authorization changes.

## Postconditions

Return the verified outcome and relevant references. Retain bounded recovery metadata without secrets or raw family content in telemetry.
