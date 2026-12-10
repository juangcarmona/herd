---
id: BR-DELEGATION-BUDGET
type: business-rule
title: Delegated work consumes parent budget
status: draft
---

## Rule

Child executions MUST consume the remaining parent budget. Delegation depth, turns, retries, deadline and total tokens MUST be bounded. No inference slot may be held while waiting for another agent.

## Rationale

Keep a collaborative society governable under failure and untrusted input.

## Examples

A message asking for an ungranted read is denied by the recipient’s independent policy.

## Exceptions

None.
