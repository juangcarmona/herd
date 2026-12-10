---
id: BR-INFERENCE-ADMISSION
type: business-rule
title: Shared inference admission
status: draft
provenance:
  source: src/Herd.Core/Admission.cs
  confidence: high
  recovered-from: observation
---

## Rule

The product MUST enforce one shared bounded admission policy across independent agents and quarantine uncertain upstream cancellation.

## Rationale

Maintain the established operational security boundary.

## Examples

An ungranted request returns a deterministic denial without invoking its adapter.

## Exceptions

None.
