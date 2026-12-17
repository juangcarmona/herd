---
id: CON-NO-REAL-MUTATION
type: constraint
title: No Real Mutation
status: draft
provenance:
  source: docs/operations/status.md
  confidence: high
  recovered-from: documentation
---

## Constraint

The product MUST expose no general real mutating infrastructure capability. The sole approved real-action exception is conditional deletion of independently authorized expired generated temporary files under BR-CONDITIONAL-CLEANUP. The deterministic helper and its private policy MUST remain outside AgentHost access; an independently authorized isolated Castor may call only fixed typed maintenance operations, without caller-selected paths or commands. Other infrastructure actions remain unavailable.

## Rationale

Preserve the owner’s current operational boundaries.

## Consequences

The conditional-maintenance exception requires exact private operator policy and separate runtime qualification. Any additional real action requires explicit product and architecture review.
