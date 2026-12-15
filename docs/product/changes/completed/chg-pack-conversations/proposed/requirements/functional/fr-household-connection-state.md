---
id: FR-HOUSEHOLD-CONNECTION-STATE
type: functional-requirement
title: Truthful household connection and authorization state
status: active
derived-from:
- UC-HOUSEHOLD-CONNECTION
verification:
- scenario: "An unconfigured or revoked connection is not shown as operational; actual verified reads have separate revision-bound evidence."
---

## Requirement

The product MUST distinguish configuration, credential presence, authorization readiness and actual source verification, and support provider browser authorization without exposing secrets to agents.

## Rationale

The operator needs a continuing, understandable interaction with the pack while exact authority remains independently enforced.
