---
id: UC-EDIT-AGENT-DEFINITION
type: use-case
title: Edit and activate an agent definition
status: draft
primary-actor: ACT-HUMAN-OPERATOR
bounded-context: BC-OPERATOR-EXPERIENCE
governed-by:
- BR-DEFINITION-NO-GRANTS
provenance:
  source: src/Herd.Core/AgentCatalog.cs
  confidence: high
  recovered-from: observation
---

## Goal

Edit and activate an agent definition

## Trigger

The operator opens the current trusted-LAN definition editor.

## Preconditions

An operator-managed configuration and eligible authenticated runtime are available.

## Main Flow

1. The operator edits JSON or instructions.
2. Validation rejects incomplete or invalid definitions.
3. The operator saves a revision-bound draft.
4. Authorized activation waits for idle work and requests supervised restart.

## Alternative Flows

Unavailable observations retain an unknown or unavailable state.

## Failure Conditions

Authorization, validation, deadline and admission failures terminate or deny the bounded request.

## Postconditions

A validated private definition is retained; source policy and existing grants remain unchanged.
