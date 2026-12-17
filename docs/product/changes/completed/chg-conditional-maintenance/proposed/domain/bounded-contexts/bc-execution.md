---
id: BC-EXECUTION
type: bounded-context
title: Execution and Actuation
status: draft
provenance:
  source: docs/architecture/05-building-block-view/README.md
  confidence: high
  recovered-from: documentation
---

## Responsibility

Owns bounded executions, idempotency and results.

## Language

Use explicit requested, granted, observed and verified states.

## Boundaries

Synthetic actuation remains available. The approved conditional-maintenance slice additionally owns a deterministic operator-side temporary-file operation under BR-CONDITIONAL-CLEANUP. Castor receives only independently granted typed planning and cleanup operations; agents do not gain shell access or policy authority. Other real mutations require a separate decision.

## External Relationships

See the canonical architecture building block and security views for existing implementation boundaries.
