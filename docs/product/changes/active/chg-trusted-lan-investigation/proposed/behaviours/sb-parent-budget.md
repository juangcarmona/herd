---
id: SB-PARENT-BUDGET
type: structured-behaviour
title: Terminate an exhausted delegation tree
status: draft
illustrates:
- UC-COLLABORATIVE-INVESTIGATION
- BR-DELEGATION-BUDGET
given:
- An investigation has consumed its shared execution allowance
when: A participant requests another child task
then:
- The child is not started
- The investigation records budget exhaustion
---

## Intent

Terminate an exhausted delegation tree

## Boundaries

Synthetic deterministic evaluation precedes optional bounded local-model qualification.
