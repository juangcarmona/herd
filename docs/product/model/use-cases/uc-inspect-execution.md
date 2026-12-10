---
id: UC-INSPECT-EXECUTION
type: use-case
title: Inspect agent execution metadata
status: draft
primary-actor: ACT-HUMAN-OPERATOR
bounded-context: BC-OPERATOR-EXPERIENCE
governed-by:
- BR-KERNEL-IDENTITY
- BR-EVIDENCE-PROVENANCE
provenance:
  source: src/Herd.Core/Telemetry.cs
  confidence: high
  recovered-from: observation
---

## Goal

Inspect agent execution metadata

## Trigger

The operator opens the agent’s execution view.

## Preconditions

An operator-managed configuration and eligible authenticated runtime are available.

## Main Flow

1. The agent console requests its own authenticated metadata.
2. The gateway projects only that principal’s history.
3. Measured timings and available usage are displayed.

## Alternative Flows

Unavailable observations retain an unknown or unavailable state.

## Failure Conditions

Authorization, validation, deadline and admission failures terminate or deny the bounded request.

## Postconditions

Missing token measurements remain unknown; raw prompts are excluded from gateway telemetry.
