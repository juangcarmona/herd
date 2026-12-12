---
id: SB-HOME-AREA-OVERRIDE
type: structured-behaviour
title: Respect an entity-specific room assignment
status: draft
illustrates:
- BR-HOME-SENSOR-IDENTITY
given:
- A device is assigned to the living room
- Its permitted temperature entity is explicitly assigned to the study
when: Shepherd looks up temperature sensors in the study
then:
- The temperature entity is included with the study as its effective room
- The result identifies the entity assignment as the room source
- The device assignment does not replace the entity assignment
---

## Intent

Resolve entity overrides before applying device-area inheritance.

## Boundaries

The source assignments are read without changing either the entity or the device.
