---
id: UC-PACK-CONVERSATION
type: use-case
title: Continue a conversation with the pack
status: active
primary-actor: ACT-HUMAN-OPERATOR
supporting-actors:
- ACT-SPECIALIZED-AGENT
bounded-context: BC-AGENT-MANAGEMENT
governed-by:
- BR-KERNEL-IDENTITY
- BR-EXACT-GRANTS
- BR-DURABLE-EXCHANGE
- BR-HUMAN-CONTROL
- BR-EVIDENCE-PROVENANCE
---

## Goal

Continue a conversation with the pack while preserving independent source authority and an inspectable outcome.

## Trigger

The operator returns to an existing conversation or sends a follow-up.

## Preconditions

The shared trusted-LAN operator workspace and eligible authenticated agents are configured. Source operations require their exact independent grants and current connection prerequisites.

## Main Flow

1. The operator expresses or confirms the intended task in a persistent conversation.
2. Retain public messages and participant identities across reload and restart; construct explicit thread context for the next turn. Let the operator inspect and reset context without truncating retained answers. A running task interrupted by restart becomes uncertain instead of being silently replayed.
3. The operator sees the recorded public outcome and the evidence or missing prerequisite that supports it.

## Alternative Flows

The operator can cancel or supply a clarification without granting new capabilities. Missing human provider login remains an explicit pending interaction.

## Failure Conditions

Invalid identity, missing grants, unavailable source, exhausted admission or storage failure produces an explicit refusal or unavailable result. A process interruption records uncertainty; it does not fabricate completion or silently repeat a source operation.

## Postconditions

The public exchange, participants and actual state remain inspectable privately. No credential, raw private reasoning or new infrastructure permission is introduced by conversation membership. Source records, telemetry and operator history keep their distinct purposes.
