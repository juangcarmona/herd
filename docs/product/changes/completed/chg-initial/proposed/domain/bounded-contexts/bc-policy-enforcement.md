---
id: BC-POLICY-ENFORCEMENT
type: bounded-context
title: Policy Enforcement
status: draft
provenance:
  source: docs/architecture/05-building-block-view/README.md
  confidence: high
  recovered-from: documentation
---

## Responsibility

Owns exact capability, caller and resource authorization.

## Language

Use explicit requested, granted, observed and verified states.

## Boundaries

Agent Management requests capabilities; adapters execute only allowed typed requests.

## External Relationships

See the canonical architecture building block and security views for existing implementation boundaries.
