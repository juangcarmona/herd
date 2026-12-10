---
id: BR-EXACT-GRANTS
type: business-rule
title: Exact independent authorization
status: draft
provenance:
  source: src/Herd.Core/Gateway.cs
  confidence: high
  recovered-from: observation
---

## Rule

The product MUST require an exact independent capability, node and resource grant together with the agent’s requested capability and declared scope. Missing grants MUST deny execution.

## Rationale

Maintain the established operational security boundary.

## Examples

An ungranted request returns a deterministic denial without invoking its adapter.

## Exceptions

None.
