---
id: BR-DEFINITION-NO-GRANTS
type: business-rule
title: Definitions cannot grant permissions
status: draft
provenance:
  source: src/Herd.Core/AgentCatalog.cs
  confidence: high
  recovered-from: observation
---

## Rule

The product MUST preserve independent grants during definition editing and MUST create new animal identities with zero grants.

## Rationale

Maintain the established operational security boundary.

## Examples

An ungranted request returns a deterministic denial without invoking its adapter.

## Exceptions

None.
