---
id: SB-RELOAD-HISTORY
type: structured-behaviour
title: Retain public history after reload
status: draft
illustrates:
- UC-COLLABORATIVE-INVESTIGATION
- BR-DELEGATION-BUDGET
given:
- A bounded investigation has completed
when: The operator reloads the conversation
then:
- The retained messages and evidence references are displayed
- No infrastructure operation is repeated
---

## Intent

Retain public history after reload

## Boundaries

Synthetic deterministic evaluation precedes optional bounded local-model qualification.
