---
id: FR-CONFIRMED-READ-ROUTINE
type: functional-requirement
title: Confirmed read-only routines
status: active
derived-from:
- UC-READ-ROUTINE
verification:
- scenario: "A due occurrence runs once; restart does not replay uncertain work, and missing consent or a write request is refused."
---

## Requirement

The product MUST retain explicit schedule and timezone, pause/resume/run-now controls and durable occurrence identity for owner-confirmed read-only routines using unchanged source grants.

## Rationale

The operator needs a continuing, understandable interaction with the pack while exact authority remains independently enforced.
