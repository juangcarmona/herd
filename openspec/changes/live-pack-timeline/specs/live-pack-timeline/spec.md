<!-- pdac-scope: cited -->
<!-- pdac:cite id="FR-PACK-PROGRESS" digest="sha256:7ad106d3a92761fdd4b379504c807df46e6fb23b278b523cbbf65235e8dea80a" -->
<!-- pdac:cite id="UC-PACK-CONVERSATION" digest="sha256:d018a4b702be8faf91845101c7b9f99f390046c3bce6518c08b98ffca8096cc1" -->

## ADDED Requirements

### Requirement: Observe public pack responses incrementally
The product SHALL show public model response text and observed participant cycles
without changing the authority or finality of retained conversation messages.

#### Scenario: Text before completion
- **WHEN** an authenticated pack execution receives public provider text
- **THEN** the operator sees that text before the provider finishes
- **AND** the task is not shown as completed until its existing completion succeeds
- **AND** private reasoning and tool arguments are absent from public progress

#### Scenario: Tool and response cycles
- **WHEN** the provider returns fragmented tool calls and later public text
- **THEN** MAF receives the reconstructed calls through the existing gateway
- **AND** source policy, budgets and participant identities remain unchanged

### Requirement: Recover visible progress without replaying work
The product SHALL retain explicit incomplete progress and recover subscriptions
without cancelling or repeating an execution.

#### Scenario: Operator connection loss
- **WHEN** the browser event connection closes and reconnects
- **THEN** current recorded progress is restored using stable identities
- **AND** no new model request or source operation is started by the subscription

#### Scenario: Provider interruption
- **WHEN** a provider stream terminates without its required completion markers
- **THEN** public text is retained as incomplete
- **AND** ambiguous upstream computation retains existing fail-closed quarantine

### Requirement: Keep the timeline compact and usable
The interface SHALL distinguish subdued public activity from response text and
preserve accessible interaction, participant attribution and responsive layout.

#### Scenario: Inspect a completed cycle
- **WHEN** an operator expands a compact cycle
- **THEN** its observed source activity can be read without losing keyboard focus
- **AND** the interface supports light and dark themes and enlarged text
