<!-- pdac-scope: cited -->
<!-- pdac:cite id="UC-PACK-CONVERSATION" digest="sha256:d018a4b702be8faf91845101c7b9f99f390046c3bce6518c08b98ffca8096cc1" -->
<!-- pdac:cite id="UC-PACK-CONSULTATION" digest="sha256:6500ab668bbda889e84e8271093681b1e3f091b228caf81167a11a9ed64661dc" -->
<!-- pdac:cite id="UC-PACK-QUESTION" digest="sha256:3aba6638cc44147cee65645a091e56ba26c0de17239a36178b9ffd02310b5ee1" -->
<!-- pdac:cite id="UC-HOUSEHOLD-CONNECTION" digest="sha256:0d2f8c0456af2e60786da655b2a7311595691360bb998356106fa45196cb2dad" -->
<!-- pdac:cite id="UC-READ-ROUTINE" digest="sha256:8a9772e1c1939bc538b3f5e3b382ff02e2f47b1bd27c0fd6fe797ebf0de83e79" -->
<!-- pdac:cite id="FR-PACK-PROGRESS" digest="sha256:7ad106d3a92761fdd4b379504c807df46e6fb23b278b523cbbf65235e8dea80a" -->

# pack-conversations Specification

## Purpose
Provide a continuing operator conversation with Owl and independently authorized specialists, preserving explicit context, resumable questions, inspectable progress, truthful household connection state and confirmed read-only routines.

## Requirements

### Requirement: Continuing operator conversation

The system SHALL retain ordered public exchanges and participant identities and supply bounded explicit thread context to subsequent runs. Full retained answers MUST remain inspectable. A reset MUST exclude earlier exchanges from future context. Interrupted claimed work MUST become uncertain without automatic replay.

#### Scenario: Follow-up after reload

- **WHEN** the operator returns to a thread and asks a contextual follow-up
- **THEN** the eligible specialist receives the selected thread context and answers under its own identity

#### Scenario: Shared navigation preserves conversation and editor state

- **WHEN** the operator moves between Conversations, Agents, Activity and Settings
- **THEN** the same workspace preserves the selected thread and in-page drafts, and browser history restores selected identifiers
- **AND** opening an older independent request does not replay it or add it to the conversation context

#### Scenario: Pack is disabled

- **WHEN** pack conversations are not enabled
- **THEN** messaging is visibly unavailable while existing agent information, request history and settings remain accessible

### Requirement: Authorized consultation and clarification

Owl SHALL be the default interlocutor. Consultation MUST require an exact independent communication grant and preserve recipient source authority. Questions SHALL have explicit waiting and idempotent answer transitions, with no inference reservation while waiting.

#### Scenario: Specialist asks for a sensor choice

- **WHEN** a permitted specialist needs a clarification
- **THEN** the conversation shows its structured choices and resumes once after an accepted operator answer

#### Scenario: Missing communication permission

- **WHEN** a speaker requests a recipient outside its communication grants
- **THEN** the gateway refuses consultation before recipient inference

### Requirement: Inspectable progress and connections

The system SHALL distinguish activity, waiting, partial, denied, failed, cancelled and uncertain outcomes and support explicit stop, queue and steer semantics. Connection state MUST distinguish setup, credential presence, readiness and actual source verification; browser authorization MUST keep secrets outside model context.

#### Scenario: Missing provider consent

- **WHEN** a configured source lacks actual authorization
- **THEN** the interface shows a pending connection requirement and does not claim a successful household read

### Requirement: Confirmed read-only routines

A routine SHALL require explicit confirmation, schedule and timezone, retain durable occurrence identity and report news, no news, unavailable and failure separately. It MUST NOT grant write or source authority. Uncertain claimed occurrences MUST NOT be replayed automatically.

#### Scenario: Unavailable source is not no-news

- **WHEN** a confirmed routine cannot read its authorized source
- **THEN** the occurrence records unavailable or failure and does not claim the source was unchanged
