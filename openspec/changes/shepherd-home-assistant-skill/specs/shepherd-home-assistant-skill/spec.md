<!-- pdac-scope: cited -->
<!-- pdac:cite id="FR-SHEPHERD-HOME-ASSISTANT-SKILL" digest="sha256:6ae6d544cb8721c7a2c5aab8fad3805062523a6c4df974e5c58b87d987c15923" -->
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

### Requirement: Supervised private mobile authorization

The system SHALL offer a bounded private-browser authorization handoff to Home
Assistant without collecting its password or asking for credentials in chat.
The handoff MUST bind the callback to its one-use state and initiating browser,
stage credentials outside Git with owner-only permissions, and preserve the
running runtime. HA account permissions MUST be disclosed before authorization;
agent authority remains limited by independent grants and the configured sensors.

#### Scenario: Authorization and scoped state verification

- **WHEN** the person signs in to HA and returns a valid callback within the private invitation window
- **THEN** one configured sensor is verified and a separate OAuth runtime candidate is staged without service activation

#### Scenario: Replayed or foreign callback

- **WHEN** a callback is repeated or lacks the initiating browser cookie or correct state
- **THEN** no authorization code is exchanged

#### Scenario: Gateway renewal and withdrawal

- **WHEN** an accepted OAuth file has an expiring access token
- **THEN** only the gateway renews it at the fixed HA root while preserving the original refresh token and private storage
- **AND** an expired local grant, deleted file, mismatched binding or rejected refresh yields unavailable without another credential source
