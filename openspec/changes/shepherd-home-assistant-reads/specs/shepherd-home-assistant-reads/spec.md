<!-- pdac-scope: cited -->

## ADDED Requirements

### Requirement: Focused household sensor lookup
The candidate SHALL provide the approved sensor lookup within independently permitted house and entity scope, retaining authoritative room assignment, explicit ambiguity and bounded matching evidence.

<!-- pdac:cite id="FR-HOME-SENSOR-LOOKUP" digest="sha256:11cc895b909559652650ed2753884d5eabaac03b0fd6bd2c06810a960fd49149" -->
<!-- pdac:cite id="BR-HOME-SENSOR-IDENTITY" digest="sha256:53d4d02434dcaf2ad202b86fe8d9685499189cf02485af92b9fbc5cc532e5346" -->

#### Scenario: Living-room lookup and entity override
- **GIVEN** synthetic permitted sensors with device and entity area assignments
- **WHEN** Shepherd asks for temperature sensors in the living room or study
- **THEN** only permitted matches are returned and an entity's explicit room takes precedence over its device room
- **AND** unassigned, ambiguous, incomplete and truncated results remain explicit

#### Scenario: Deny broadened scope and unsafe arguments
- **WHEN** a caller changes principal, node, resource, entity scope or supplies unknown fields, invalid IDs or an arbitrary endpoint
- **THEN** the gateway rejects or denies the request before source network access

### Requirement: Identified sensor state and time semantics
The candidate SHALL read one permitted entity state, preserving source identity, value, unit, availability and time semantics without presenting cached values as current physical measurements.

<!-- pdac:cite id="FR-HOME-ENTITY-STATE" digest="sha256:624a2fcb6e871e92c9422a89038b1d61dc0d9629970a690137975c3c53ff1a3d" -->

#### Scenario: Natural-language synthetic MAF journey
- **GIVEN** an owned synthetic Home Assistant API and fake inference using the actual candidate gateway and AgentHost
- **WHEN** the operator asks for the living-room temperature without providing an entity ID
- **THEN** MAF invokes discovery followed by state retrieval and reports the identified sensor's returned value and unit
- **AND** the agent and model context receive no Home Assistant credential

#### Scenario: Unavailable or malformed source
- **WHEN** the credential is missing, the source rejects authentication, redirects, exceeds limits, returns invalid data, becomes unavailable or the deadline expires
- **THEN** the result is explicit and bounded and no legacy cached temperature is silently substituted
- **AND** unknown units and physical sample times remain unknown
