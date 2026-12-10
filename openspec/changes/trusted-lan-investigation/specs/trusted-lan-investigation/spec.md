<!-- pdac-scope: cited -->

## ADDED Requirements

### Requirement: Authorized read-only collaboration
The candidate SHALL provide the owner-authorized trusted-LAN Hawk-to-Spider investigation without expanding live infrastructure authority.

#### Scenario: An operator investigates connectivity
- **WHEN** a trusted-LAN operator starts the bounded connectivity journey
- **THEN** Hawk discovers Spider and sends an authenticated independently authorized request
- **AND** Spider returns only independently permitted observations with evidence references
- **AND** Hawk returns a synthesis that distinguishes supported facts and uncertainty

#### Scenario: A request attempts to bypass policy
- **WHEN** a sender is forged or the recipient lacks the requested resource grant
- **THEN** the protected operation is denied without invoking its adapter

### Requirement: Durable observable termination
The candidate SHALL retain public messages and evidence, expose actual progress, terminate the complete delegation tree within its shared limits and support authorized cancellation.

#### Scenario: The operator reloads a completed investigation
- **WHEN** the operator reloads the conversation
- **THEN** its retained messages, delegation state and evidence references are displayed
- **AND** reload does not execute tools again

#### Scenario: Work is cancelled or exhausts its parent budget
- **WHEN** the authorized operator cancels eligible work or the delegation tree exhausts its allowance
- **THEN** new child work is not admitted
- **AND** the terminal state and consumed usage remain inspectable

#### Scenario: Unsafe or unavailable conditions are simulated
- **WHEN** a deterministic connectivity fixture supplies observations
- **THEN** the candidate visibly marks those observations as synthetic
- **AND** no real infrastructure mutation occurs

## Canonical security baseline

<!-- pdac:cite id="BR-KERNEL-IDENTITY" digest="sha256:401c53202b45395785dd533a7d3a5a309b9b439efe8b5e5cba16abbd27fa86bc" -->
<!-- pdac:cite id="BR-EXACT-GRANTS" digest="sha256:3c591f61727c3379805e3ed2c9b40294d3c17fca58a5dbb226f5209d42ce3fe8" -->
<!-- pdac:cite id="BR-BOUNDED-EXECUTION" digest="sha256:396fefadab6ad5d5b4e12c0746db5cfa60fc2043d270d5ab90beb49457684c5d" -->
<!-- pdac:cite id="BR-INFERENCE-ADMISSION" digest="sha256:329effd18bccd4239d284eaf4b0e03a39105586517cc8d744d3895f4ae66d383" -->
<!-- pdac:cite id="CON-NO-REAL-MUTATION" digest="sha256:f439a5bf35c47e753e7f50f7992751536f82473a48bbfa88ea2f5736b87f0b55" -->
<!-- pdac:cite id="CON-TRUSTED-LAN-BASELINE" digest="sha256:ae421f6e31b55f441012cb43451862d43e583eedc0e6c2ad1debf0efa7e1c068" -->
