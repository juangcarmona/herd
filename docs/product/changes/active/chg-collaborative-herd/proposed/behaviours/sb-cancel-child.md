---
id: SB-CANCEL-CHILD
type: structured-behaviour
title: Cancel pending specialist work
status: draft
illustrates:
- UC-COLLABORATIVE-INVESTIGATION
- BR-DELEGATION-BUDGET
given:
- An investigation is waiting for an eligible child execution
when: The authorized operator cancels it
then:
- No further child execution starts
- The cancellation and consumed budget remain inspectable
---

## Intent

Cancel pending specialist work

## Boundaries

Synthetic deterministic evaluation precedes optional bounded local-model qualification.
