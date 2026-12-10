---
id: BC-AGENT-MANAGEMENT
type: bounded-context
title: Agent Management
status: draft
provenance:
  source: docs/architecture/05-building-block-view/README.md
  confidence: high
  recovered-from: documentation
---

## Responsibility

Owns agent definitions, runtime identity, health and lifecycle.

## Language

Use explicit requested, granted, observed and verified states.

## Boundaries

Independent policy decides effective authority; editing a definition cannot issue grants.

## External Relationships

See the canonical architecture building block and security views for existing implementation boundaries.
