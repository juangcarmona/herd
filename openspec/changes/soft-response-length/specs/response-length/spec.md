<!-- pdac-scope: cited -->

## ADDED Requirements

### Requirement: Concision without default token caps

Local agents SHALL prefer concise conclusions while accepting complete responses above presentation targets. Default generation SHALL omit token caps; explicit operator caps SHALL remain supported. Model/tool limits, deadlines, authority and finite transport envelopes SHALL remain enforced.

#### Scenario: Complete response exceeds its preferred length

- **GIVEN** a complete valid structured model response within the transport envelope
- **WHEN** a summary has four sentences or a detail section exceeds 2,400 bytes
- **THEN** the complete answer and supporting detail are retained without a presentation-length failure

#### Scenario: Default local inference remains uncapped by Herd

- **GIVEN** the agent and shared token ceilings are unset
- **WHEN** an authorized model request is dispatched
- **THEN** neither generation token field is sent upstream
- **AND** actual usage remains recorded without relaxing model/tool counts or the deadline

#### Scenario: Provider output is incomplete

- **WHEN** the provider returns finish_reason length or malformed required JSON
- **THEN** Herd retains an explicit failure instead of presenting it as complete

<!-- pdac:cite id="FR-RESPONSE-BREVITY" digest="sha256:231c8a3be010b8efbe74d6ff046d02789ecbaf22a377635b054b75483a0cde27" -->
<!-- pdac:cite id="BR-DELEGATION-BUDGET" digest="sha256:39663cb016cec81260079fc237e8f7b7ef9b4a0c6e0af72e58692d6695fc18f7" -->
