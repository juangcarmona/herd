---
id: BR-BOUNDED-EXECUTION
type: business-rule
title: Bounded execution
status: draft
provenance:
  source: src/Herd.Core/State.cs
  confidence: high
  recovered-from: observation
---

## Rule

The product MUST bound each run’s tool calls, model iterations, duration, input, output, retry and reserved-token use; closed runs MUST NOT resume implicitly.

## Rationale

Maintain the established operational security boundary.

## Examples

An ungranted request returns a deterministic denial without invoking its adapter.

## Exceptions

None.
