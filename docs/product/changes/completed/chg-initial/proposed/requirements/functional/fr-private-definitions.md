---
id: FR-PRIVATE-DEFINITIONS
type: functional-requirement
title: Validated private definitions
status: draft
derived-from:
- UC-EDIT-AGENT-DEFINITION
verification:
- scenario: A stale editor revision is rejected without replacing the saved draft.
provenance:
  source: tests/Herd.Platform.Tests/Program.cs
  confidence: high
  recovered-from: documentation
---

## Requirement

The product MUST validate drafts, reject stale revisions and preserve independent policy during activation.

## Rationale

Make the existing observable contract reviewable.
