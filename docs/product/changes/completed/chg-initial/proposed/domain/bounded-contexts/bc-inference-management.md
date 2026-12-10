---
id: BC-INFERENCE-MANAGEMENT
type: bounded-context
title: Inference Management
status: draft
provenance:
  source: docs/architecture/05-building-block-view/README.md
  confidence: high
  recovered-from: documentation
---

## Responsibility

Owns shared admission, queues and request budgets.

## Language

Use explicit requested, granted, observed and verified states.

## Boundaries

Consumes an externally owned serving profile; never manages model lifecycle.

## External Relationships

See the canonical architecture building block and security views for existing implementation boundaries.
