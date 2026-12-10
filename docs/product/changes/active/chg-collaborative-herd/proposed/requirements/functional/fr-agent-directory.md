---
id: FR-AGENT-DIRECTORY
type: functional-requirement
title: Authorized agent discovery
status: draft
derived-from:
- UC-COLLABORATIVE-INVESTIGATION
verification:
- scenario: An unauthorized caller is denied directory access; an authorized result
    contains no endpoint secrets or policy files.
---

## Requirement

The product MUST let authorized participants discover relevant agent instances, actual availability and effective capability scopes without exposing credentials.

## Rationale

Deliver an independently testable operational outcome.
