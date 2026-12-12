---
id: SB-HOME-ROOM-QUERY
type: structured-behaviour
title: Resolve the living-room temperature without an entity ID in the question
status: draft
illustrates:
- UC-QUERY-HOME-SENSOR
- BR-HOME-SENSOR-IDENTITY
given:
- Home Assistant assigns one permitted temperature sensor to the living room in House A
- The sensor reports a temperature of 21.4 degrees Celsius with explicit state timestamps
when: The operator asks Shepherd for the living-room temperature in House A
then:
- Shepherd resolves the sensor through the household lookup without receiving its entity ID in the question
- The answer identifies House A, the living room and the sensor and reports 21.4 degrees Celsius
- State timestamps retain their source meaning and no unsupported physical sample time is claimed
---

## Intent

The source assignment is usable evidence, rather than a fact the operator must repeat.

## Boundaries

Synthetic Home Assistant assignments and state suffice; no device action or real-model request is required.
