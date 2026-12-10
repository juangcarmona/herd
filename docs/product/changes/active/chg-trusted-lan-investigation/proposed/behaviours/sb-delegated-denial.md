---
id: SB-DELEGATED-DENIAL
type: structured-behaviour
title: Delegation cannot bypass policy
status: draft
illustrates:
- UC-COLLABORATIVE-INVESTIGATION
- BR-COMMUNICATION-AUTHORITY
given:
- Hawk may communicate with Spider
- Spider has no grant for the requested resource
when: Hawk requests that resource from Spider
then:
- The request is denied
- The protected adapter is not invoked
- The denial remains visible in conversation history
---

## Intent

Delegation cannot bypass policy

## Boundaries

Synthetic deterministic evaluation precedes optional bounded local-model qualification.
