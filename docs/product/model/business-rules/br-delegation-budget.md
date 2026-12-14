---
id: BR-DELEGATION-BUDGET
type: business-rule
title: Delegated work consumes parent budget
status: draft
---

## Rule

The complete investigation MUST consume one shared finite budget for model calls, infrastructure tool calls, time, delegated tasks, depth and retries. Token ceilings MUST be optional and MUST NOT be imposed by default on local inference. Explicitly configured token ceilings remain enforceable for compatibility. Child limits MUST NOT exceed remaining parent allowance or the recipient's own limits. The prototype permits only Hawk to Spider at one delegation hop; Spider MUST NOT delegate back or forward. Attempts reserve allowance before work; cancellation, failure, missing usage and restart MUST NOT replenish it. No inference slot may be held while waiting for another agent.

## Rationale

Keep a collaborative society governable under failure and untrusted input.

## Examples

A failed child attempt keeps its parent reservation consumed; a continuation can use only the remaining allowance.

## Exceptions

None.
