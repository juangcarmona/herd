---
id: BR-KERNEL-IDENTITY
type: business-rule
title: Kernel-authenticated agent identity
status: draft
provenance:
  source: src/Herd.Core/Transport.cs
  confidence: high
  recovered-from: observation
---

## Rule

The product MUST derive an agent caller from kernel peer credentials and independent operator identity mappings. A caller-supplied name MUST NOT change that identity.

## Rationale

Maintain the established operational security boundary.

## Examples

An ungranted request returns a deterministic denial without invoking its adapter.

## Exceptions

None.
