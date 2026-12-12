---
id: SB-HOME-SCOPE-DENIAL
type: structured-behaviour
title: Deny an entity outside the permitted household scope
status: draft
illustrates:
- BR-EXACT-GRANTS
- UC-QUERY-HOME-SENSOR
given:
- Shepherd has a read grant for selected entities in House A
- The requested entity belongs to House B or lies outside the selected entity scope
when: Shepherd requests the entity state
then:
- The gateway denies the request before contacting Home Assistant
- No source endpoint, credential or device state is returned
---

## Intent

An entity ID or a shared Home Assistant server does not independently grant access.

## Boundaries

Use a counting fake source to verify zero source requests; no live credential is needed.
