---
id: UC-REQUEST-BASTION-MAINTENANCE
type: use-case
title: Request and confirm Castor maintenance in a conversation
status: active
primary-actor: ACT-HUMAN-OPERATOR
supporting-actors:
- ACT-SPECIALIZED-AGENT
bounded-context: BC-EXECUTION
governed-by:
- BR-CONDITIONAL-CLEANUP
- BR-EXACT-GRANTS
- BR-BOUNDED-EXECUTION
- BR-EVIDENCE-PROVENANCE
---

## Goal

Request the existing fixed Bastion temporary-cache operation from the shared operator conversation and inspect its verified result there.

## Trigger

The operator asks Owl or Castor for bounded Bastion cleanup.

## Preconditions

Castor has independent exact plan/cleanup grants and valid private policy. Owl requires an independent consultation grant to Castor. Conversation/model text alone cannot authorize an effect.

## Main Flow

1. Offer a fixed Bastion temporary-cache confirmation card without choosing paths or executing cleanup.
2. The operator explicitly confirms that card through the trusted operator interface before its expiry.
3. Admit one durable Castor execution under its own identity, without a model call for planning or deletion.
4. Use existing deterministic planning, current pressure, candidate checks and limits. Retain the actual gateway receipt in the conversation.
5. Report removed entries/allocation and remaining pressure, or no candidates, blocked/denied scope, partial result or uncertainty. Cleaning a tmpfs does not imply root-disk recovery.

## Alternative Flows

Cancel, expiry or missing authority produces no execution. Repeated confirmation returns the existing queued work. Advice may consult Castor without creating a proposal. Read-only routines cannot propose or confirm maintenance.

## Failure Conditions

Restart or cancellation after a possible effect remains uncertain without automatic replay. Agent/model-supplied success text cannot replace the gateway receipt. Confirmation does not expand the independently approved roots or retention.

## Postconditions

The operator sees a durable proposal/decision and an attributed receipt-derived result. No shell, policy access, remote actuation or broader deletion authority is granted.
