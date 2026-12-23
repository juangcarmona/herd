---
id: UC-REQUEST-CHANNEL-WORK
type: use-case
title: Request bounded work in a messaging group
status: draft
primary-actor: ACT-CHANNEL-PARTICIPANT
supporting-actors:
  - ACT-SPECIALIZED-AGENT
governed-by:
  - BR-EXACT-GRANTS
  - BR-BOUNDED-EXECUTION
  - BR-COMMUNICATION-AUTHORITY
---

## Goal

Get a useful answer or authorized publication from Herd by addressing it in the
group.

## Trigger

A linked participant explicitly addresses the paired bot in an original message.

## Preconditions

The group and actor are currently authorized for the requested operation.
A household request also requires current household authorization and a
destination that can receive the result.

## Main Flow

1. Herd admits an eligible request once and selects an authorized operation.
2. The selected operation returns scoped results. Herd uses a permitted specialist
   when the request needs agent work.
3. Herd checks the destination again and sends one reply or a separately
   authorized mission publication.
4. Herd records the delivery outcome.

## Alternative Flows

Ordinary group messages produce no request. A household draft can return a link
to authenticated review in the family application. An operator can request the
same approved publication from the Herd workspace.

## Failure Conditions

A revoked binding, unauthorized source or unverified group prevents disclosure.
Unavailable data remains distinct from an empty result. An uncertain send is
recorded for reconciliation and is not automatically repeated.

## Postconditions

The authorized requester can distinguish acceptance, execution and delivery.
A household record changes only through that application's approved workflow.
