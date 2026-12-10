---
id: UC-READ-OBSERVATIONS
type: use-case
title: Read scoped infrastructure observations
status: draft
primary-actor: ACT-SPECIALIZED-AGENT
bounded-context: BC-INFRASTRUCTURE-OBSERVABILITY
governed-by:
- BR-EXACT-GRANTS
- BR-EVIDENCE-PROVENANCE
provenance:
  source: src/Herd.Core/Gateway.cs
  confidence: high
  recovered-from: observation
---

## Goal

Read scoped infrastructure observations

## Trigger

An agent requests an allowed resource observation.

## Preconditions

An operator-managed configuration and eligible authenticated runtime are available.

## Main Flow

1. The gateway authenticates the principal.
2. Independent policy validates the exact tuple.
3. A deterministic adapter reads the allowed source.
4. The result retains source and freshness limitations.

## Alternative Flows

Unavailable observations retain an unknown or unavailable state.

## Failure Conditions

Authorization, validation, deadline and admission failures terminate or deny the bounded request.

## Postconditions

The caller receives only the authorized projection.
