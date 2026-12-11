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

The product MUST let the operator discover Suricata, Hawk and Spider, and let Hawk discover only independently communication-authorized Spider scope and bounded availability. Requested capability, effective authority, busy, offline and unknown states MUST remain distinct. Discovery MUST NOT reveal instructions, endpoints, credentials, policy files or unauthorized conversations.

## Rationale

Deliver an independently testable operational outcome.
