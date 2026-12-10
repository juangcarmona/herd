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

Only synthetic actuation exists; real mutations require a separate decision.

## External Relationships

See the canonical architecture building block and security views for existing implementation boundaries.
