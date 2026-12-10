---
id: FR-BOUNDED-ASSESSMENT
type: functional-requirement
title: Bounded specialist assessment
status: draft
derived-from:
- UC-CONSULT-AGENT
verification:
- scenario: A model repeatedly requests tools; configured iteration and tool limits
    terminate the execution.
provenance:
  source: tests/Herd.Platform.Tests/Program.cs
  confidence: high
  recovered-from: documentation
---

## Requirement

The product MUST return a bounded specialist result or explicit failure under the configured execution budget.

## Rationale

Make the existing observable contract reviewable.
