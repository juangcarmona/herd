---
id: FR-HOME-ENTITY-STATE
type: functional-requirement
title: Read the state of one permitted household entity
status: draft
derived-from:
- UC-QUERY-HOME-SENSOR
- BR-HOME-SENSOR-IDENTITY
verification:
- scenario: A resolved sensor returns its value, unit, availability and source timestamps without substituting an old cached value.
- scenario: An ungranted entity request is denied before Home Assistant is contacted.
---

## Requirement

The product MUST let Shepherd read the state of one identified and independently
permitted Home Assistant sensor entity. The result MUST retain source identity,
retrieval time, source state timestamps, availability, value and unit when present.
An unavailable source, unknown state or unknown physical sample time MUST remain
explicit. The read MUST NOT call device actions, mutate source configuration,
retrieve camera/media content or expose adapter credentials.

## Rationale

Answer a room question from its identified sensor while preserving the distinction
between Home Assistant state and a newly measured physical sample.
