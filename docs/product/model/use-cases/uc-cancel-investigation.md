---
id: UC-CANCEL-INVESTIGATION
type: use-case
title: Cancel an active collaborative investigation
status: draft
primary-actor: ACT-HUMAN-OPERATOR
bounded-context: BC-COMMONS
governed-by:
- BR-HUMAN-CONTROL
- BR-DELEGATION-BUDGET
---

## Goal

Cancel an active collaborative investigation

## Trigger

The operator requests cancellation of an existing eligible investigation.

## Preconditions

An accepted product baseline and independently authorized participants exist.

## Main Flow

1. The operator selects an eligible active investigation.
2. The product authorizes cancellation.
3. Pending child work stops and no new work is admitted.
4. Terminal states and consumed budgets remain inspectable.

## Alternative Flows

Cancelling an already terminal task returns its retained terminal state. An inaccessible or unknown task does not reveal conversation content.

## Failure Conditions

Denied authority, expired work, unavailable inference, child failure or exhausted budget produce explicit terminal results without uncontrolled retry.

## Postconditions

Messages, evidence references, actual usage and termination remain inspectable; no real infrastructure mutation occurs.
