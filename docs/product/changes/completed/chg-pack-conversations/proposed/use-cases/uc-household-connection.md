---
id: UC-HOUSEHOLD-CONNECTION
type: use-case
title: Connect and inspect a household source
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

Connect and inspect a household source while preserving independent source authority and an inspectable outcome.

## Trigger

The operator opens household connection settings or a source read is unavailable.

## Preconditions

The shared trusted-LAN operator workspace and eligible authenticated agents are configured. Source operations require their exact independent grants and current connection prerequisites.

## Main Flow

1. The operator expresses or confirms the intended task in a persistent conversation.
2. Show configured connection, credential presence, actual readiness and last verified read as separate facts. Authorize through the provider browser login without secrets in chat or model context. Keep credential renewal and revocation in the gateway. HA sensor scope and DomusMind adult consent, selected children and authoritative timezone remain binding; HouseholdWrites stays disabled.
3. The operator sees the recorded public outcome and the evidence or missing prerequisite that supports it.

## Alternative Flows

The operator can cancel or supply a clarification without granting new capabilities. Missing human provider login remains an explicit pending interaction.

## Failure Conditions

Invalid identity, missing grants, unavailable source, exhausted admission or storage failure produces an explicit refusal or unavailable result. A process interruption records uncertainty; it does not fabricate completion or silently repeat a source operation.

## Postconditions

The public exchange, participants and actual state remain inspectable privately. No credential, raw private reasoning or new infrastructure permission is introduced by conversation membership. Source records, telemetry and operator history keep their distinct purposes.
