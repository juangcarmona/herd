---
id: SB-HOME-UNAVAILABLE-STATE
type: structured-behaviour
title: Preserve source unavailability instead of reusing an old temperature
status: draft
illustrates:
- UC-QUERY-HOME-SENSOR
- BR-EVIDENCE-PROVENANCE
given:
- The requested sensor identity has been resolved
- Home Assistant is unreachable or returns an unavailable entity state
- An older household cache contains a numeric value for the sensor
when: The operator asks for the sensor's current temperature
then:
- Shepherd reports the source or entity unavailability
- The old cached value is not presented as the current temperature
---

## Intent

Known identity does not establish a current value.

## Boundaries

The source failure and older cache are synthetic; the cache is not promoted into current source evidence.
