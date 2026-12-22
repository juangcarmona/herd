---
id: FR-FAMILY-SPECIALIST-EVIDENCE
type: functional-requirement
title: Select authorized family evidence with Shepherd
status: draft
derived-from:
  - UC-REQUEST-FAMILY-SPECIALIST
verification:
  - id: FAMILY-EXACT-AUDIENCE
    scenario: A request with the wrong audience or revoked service grant produces no evidence.
  - id: FAMILY-BOUNDED-SELECTION
    scenario: An explicit specialist request selects original authorized rows and attributes a successful local inference to Shepherd.
  - id: FAMILY-REPLAY
    scenario: The same request after restart cannot rerun inference or recover the prior answer.
  - id: FAMILY-DIRECT-READ
    scenario: Direct Agenda and shared shopping reads remain available from DomusMind when Herd is offline.
---

## Requirement

Herd MUST admit one explicit Shepherd selection request only from the
independently authorized service for the exact household, audience and
operation. The result MUST contain only entries from the supplied authorized
projection. The execution uses the approved local model with no tools or
provider fallback. Revoked or unverifiable authority prevents disclosure.
Questions, evidence and answers MUST stay outside durable execution records,
Pack history and telemetry.

## Rationale

A member can get specialist help in the existing private family channel
under its current disclosure policy.
