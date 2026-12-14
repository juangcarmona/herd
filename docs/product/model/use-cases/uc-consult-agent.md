---
id: UC-CONSULT-AGENT
type: use-case
title: Consult a bounded specialist
status: draft
primary-actor: ACT-HUMAN-OPERATOR
bounded-context: BC-AGENT-MANAGEMENT
governed-by:
- BR-KERNEL-IDENTITY
- BR-EXACT-GRANTS
- BR-BOUNDED-EXECUTION
- BR-INFERENCE-ADMISSION
- BR-DURABLE-EXCHANGE
provenance:
  source: src/Herd.AgentHost/Program.cs
  confidence: high
  recovered-from: observation
---

## Goal

Consult a bounded specialist

## Trigger

The operator requests an assessment from an existing agent.

## Preconditions

An operator-managed configuration and eligible authenticated runtime are available.

## Main Flow

1. The operator selects the specialist and submits a bounded question.
2. The specialist starts its own authenticated execution and records the public question before inference.
3. Authorized tools return scoped observations.
4. The specialist records and returns its public response with measured execution metadata.
5. The operator inspects the task card and shared request history without invoking tools or inference.

## Alternative Flows

Unavailable observations retain an unknown or unavailable state.

## Failure Conditions

Authorization, validation, deadline and admission failures terminate or deny the bounded request.

## Postconditions

The public question, response and termination are retained in private operator-owned history, shared by trusted-LAN operators. They remain separate from telemetry and are never reused automatically as model context. In-flight work interrupted by restart becomes uncertain and is never replayed automatically. History admission fails before inference if bounded durable storage is unavailable or full.
