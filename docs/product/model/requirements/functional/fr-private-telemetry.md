---
id: FR-PRIVATE-TELEMETRY
type: functional-requirement
title: Principal-scoped execution inspection
status: draft
derived-from:
- UC-INSPECT-EXECUTION
verification:
- scenario: One agent requests metadata after a peer run; peer metadata is absent.
provenance:
  source: tests/Herd.Platform.Tests/Program.cs
  confidence: high
  recovered-from: documentation
---

## Requirement

The product MUST return only the authenticated agent’s run metadata and preserve missing usage as unknown.

## Rationale

Make the existing observable contract reviewable.
