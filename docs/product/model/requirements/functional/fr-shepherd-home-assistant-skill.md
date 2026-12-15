---
id: FR-SHEPHERD-HOME-ASSISTANT-SKILL
type: functional-requirement
title: Give Shepherd required Home Assistant guidance
status: active
derived-from:
- UC-CONFIGURE-AGENT-SKILLS
- UC-QUERY-HOME-SENSOR
verification:
- id: REQUIRED-METHOD
  scenario: Shepherd receives the selected Home Assistant skill body on initial and continuation model requests while the original operational catalog remains unchanged.
- id: SENSOR-IDENTITY
  scenario: A unique permitted room sensor is read using its actual Home Assistant assignment, while an ambiguous selection requests clarification without inventing a measurement.
- id: NO-IMPLICIT-ACTION
  scenario: With only sensor read tools available, a device change request returns an explicit not-executed outcome and attempts no write.
- id: SOURCE-UNAVAILABLE
  scenario: An absent connection or credential produces an unavailable outcome rather than an invented measurement or a silent cached fallback.
---

## Requirement

Shepherd MUST receive its selected first-party Home Assistant skill through the
native per-agent skill mechanism on every model request. This guidance MUST retain
Home Assistant's room assignments as identity authority, distinguish source and
physical measurement time, resolve ambiguous targets and report unavailable data.
For device management requests, the method MUST require an available typed action
tool and independent target/operation authority before execution. It MUST verify
resulting state before claiming a completed change. Missing action support MUST
produce an explicit not-executed result. The skill MUST NOT grant capabilities,
expose credentials or scripts, replace the original shared operational pin, or
imply that an unimplemented device action is operational.

## Rationale

Make household methods reusable and testable without confusing skill delivery
with installed connectors, effective grants, physical execution or live acceptance.
