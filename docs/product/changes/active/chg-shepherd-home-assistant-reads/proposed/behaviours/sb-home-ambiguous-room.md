---
id: SB-HOME-AMBIGUOUS-ROOM
type: structured-behaviour
title: Clarify an ambiguous household sensor
status: draft
illustrates:
- UC-QUERY-HOME-SENSOR
- BR-HOME-SENSOR-IDENTITY
given:
- Two permitted temperature sensors belong to the requested house and room
- No independently configured preference selects one sensor
when: The operator asks for that room's temperature
then:
- Shepherd identifies the ambiguity and asks which sensor to use
- No single sensor is silently selected and no average is invented
---

## Intent

A room query must not disguise an arbitrary selection as a definite mapping.

## Boundaries

Clarification does not create a persistent preference or change Home Assistant assignments.
