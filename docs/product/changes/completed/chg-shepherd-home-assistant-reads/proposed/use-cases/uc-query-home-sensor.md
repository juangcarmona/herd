---
id: UC-QUERY-HOME-SENSOR
type: use-case
title: Ask Shepherd about a household sensor
status: draft
primary-actor: ACT-HUMAN-OPERATOR
bounded-context: BC-INFRASTRUCTURE-OBSERVABILITY
governed-by:
- BR-KERNEL-IDENTITY
- BR-EXACT-GRANTS
- BR-BOUNDED-EXECUTION
- BR-EVIDENCE-PROVENANCE
- BR-HOME-SENSOR-IDENTITY
---

## Goal

Obtain a sensor state for an identified house and room without knowing a technical entity ID.

## Trigger

The operator asks Shepherd a household question, such as the living-room temperature.

## Preconditions

The authenticated specialist has independent read grants and an operator-provisioned
Home Assistant connection for the relevant house and permitted entities.

## Main Flow

1. Shepherd identifies the house, room and measured property from the request.
2. A scoped lookup resolves permitted sensors using Home Assistant assignments.
3. If identity is unambiguous, a scoped read retrieves the identified entity state.
4. Shepherd reports the house, room, sensor, value, unit, availability and source
   time semantics, distinguishing state retrieval time from a physical sample time.

## Alternative Flows

Ambiguous house, room or sensor identity causes a clarification request. A missing
room assignment remains unknown. Partial or truncated lookup results are explicit.

## Failure Conditions

Missing grants, unavailable authentication, source errors, expired deadlines,
invalid arguments and unavailable entity state produce explicit bounded outcomes.

## Postconditions

The operator receives a supported answer or the specific unresolved condition.
No device state, Home Assistant configuration or cross-agent memory is changed.
