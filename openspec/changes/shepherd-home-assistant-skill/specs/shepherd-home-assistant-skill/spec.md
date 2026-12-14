<!-- pdac-scope: cited -->
<!-- pdac:cite id="UC-QUERY-HOME-SENSOR" digest="sha256:ec48fda5e37995a037a3414da89a27ae9ca2290089dd2dce33937f07dcde2913" -->

## ADDED Requirements

### Requirement: Required household method delivery

The system SHALL supply Shepherd's selected Home Assistant method through native
per-agent skill delivery on every actual model request, including continuations.
The original operational catalog MUST remain unchanged and an external catalog
MUST NOT shadow the packaged first-party method.

#### Scenario: Focused room reading

- **WHEN** a unique permitted temperature sensor is assigned to the requested area
- **THEN** Shepherd resolves it, reads its state and reports supported value and time semantics

#### Scenario: Ambiguous target

- **WHEN** several permitted temperature sensors match the requested room
- **THEN** Shepherd asks which sensor is intended without choosing a measurement

### Requirement: Explicit unavailable device management

The method SHALL require an available typed action tool and exact independent
scope before a device change. Sensor-only tools MUST NOT be presented as a way
to discover, read or control light, switch or climate entities.

#### Scenario: Read-only tools cannot switch a light

- **WHEN** the operator asks to switch off a light with only sensor read tools available
- **THEN** Shepherd reports that the operation was not executed and does not offer unsupported light-state reads
