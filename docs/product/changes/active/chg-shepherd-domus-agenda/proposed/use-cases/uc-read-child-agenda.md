---
id: UC-READ-CHILD-AGENDA
type: use-case
title: Ask Shepherd about selected children's agenda
status: draft
primary-actor: ACT-HUMAN-OPERATOR
supporting-actors:
- ACT-SPECIALIZED-AGENT
governed-by:
- BR-EXACT-GRANTS
- BR-EVIDENCE-PROVENANCE
---

## Goal

Receive only the permitted selected-child events for an explicitly resolved day.

## Trigger

The operator asks what the children have on Tuesday or an explicit calendar date.

## Preconditions

Accepted product scope, an established household time-zone authority, verified
HTTPS and OAuth prerequisites, exact policy grants, adult consent and unexpired
selected-child credentials are available. Each is independently verified.

## Main Flow

1. Authenticate Shepherd from the existing Herd kernel peer identity.
2. Check exact independent capability, node and resource grants.
3. Resolve the delegated selected-child directory through DomusMind.
4. Resolve the day from established household-local time semantics.
5. Read only the permitted children's native/imported calendar events.
6. Report the explicit date, zone, event times and any successful empty agenda.

## Alternative Flows

An ambiguous intended Tuesday requires clarification. A selected child's empty
agenda is reported only after a successful complete scoped response.

## Failure Conditions

Missing authority, unsafe transport, failed source access, expired or revoked
authorization and unexpected member scope stop the read without a false empty
answer. No cached family payload substitutes for fresh authorization.

## Postconditions

No household state changed. Credentials and raw family content are absent from
operational receipts and public delivery evidence.
