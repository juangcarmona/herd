<!-- pdac-scope: cited -->

## ADDED Requirements

### Requirement: Bounded source-linked Spanish editions

The system SHALL prepare a durable edition of up to three relevant AI developments,
with source-linked Spanish titles and one or two explanatory sentences per item,
using independently scoped evidence access and bounded execution.

<!-- pdac:cite id="UC-READ-AI-MICRO-NEWSLETTER" digest="sha256:421dd49ed2e6202935d397108922b7826e3a477dc60f4b18f72d2f6a52ac4bd4" -->
<!-- pdac:cite id="FR-DOLPHIN-AI-NEWSLETTER" digest="sha256:8213f17ea5b50ce744319b82f2ead34241a6af89ab4a390a64b8b7975a8cc5be" -->
<!-- pdac:cite id="BR-KERNEL-IDENTITY" digest="sha256:401c53202b45395785dd533a7d3a5a309b9b439efe8b5e5cba16abbd27fa86bc" -->
<!-- pdac:cite id="BR-EXACT-GRANTS" digest="sha256:3c591f61727c3379805e3ed2c9b40294d3c17fca58a5dbb226f5209d42ce3fe8" -->
<!-- pdac:cite id="BR-BOUNDED-EXECUTION" digest="sha256:396fefadab6ad5d5b4e12c0746db5cfa60fc2043d270d5ab90beb49457684c5d" -->
<!-- pdac:cite id="BR-EVIDENCE-PROVENANCE" digest="sha256:6a6fbbebe59411ccde57935fa845b6fb2bfe96b642be8da9b50c312ec1774342" -->

#### Scenario: Supported selection
- **GIVEN** fresh bounded primary-source candidates
- **WHEN** Dolphin selects up to three known candidate IDs
- **THEN** the saved edition retains deterministic source URLs and Spanish explanations
- **AND** sources and model text cannot select endpoints, grants or credentials

#### Scenario: Short or failed research
- **WHEN** fewer than three useful supported items exist
- **THEN** the edition contains fewer entries without fabricated filler
- **AND** unavailable sources, stale evidence and invalid model output remain distinguishable from successful empty research

### Requirement: Explicit channel publication and retained history

The system SHALL publish only an explicitly selected saved edition to the independently
configured channel using the existing private bot credential, retaining delivery
status and published sources to suppress repeated items.

<!-- pdac:cite id="UC-READ-AI-MICRO-NEWSLETTER" digest="sha256:421dd49ed2e6202935d397108922b7826e3a477dc60f4b18f72d2f6a52ac4bd4" -->
<!-- pdac:cite id="FR-DOLPHIN-AI-NEWSLETTER" digest="sha256:8213f17ea5b50ce744319b82f2ead34241a6af89ab4a390a64b8b7975a8cc5be" -->
<!-- pdac:cite id="BR-KERNEL-IDENTITY" digest="sha256:401c53202b45395785dd533a7d3a5a309b9b439efe8b5e5cba16abbd27fa86bc" -->
<!-- pdac:cite id="BR-EXACT-GRANTS" digest="sha256:3c591f61727c3379805e3ed2c9b40294d3c17fca58a5dbb226f5209d42ce3fe8" -->
<!-- pdac:cite id="BR-BOUNDED-EXECUTION" digest="sha256:396fefadab6ad5d5b4e12c0746db5cfa60fc2043d270d5ab90beb49457684c5d" -->
<!-- pdac:cite id="BR-EVIDENCE-PROVENANCE" digest="sha256:6a6fbbebe59411ccde57935fa845b6fb2bfe96b642be8da9b50c312ec1774342" -->

#### Scenario: Selected edition
- **GIVEN** a saved edition and a configured numeric channel identity with username
- **WHEN** the operator explicitly publishes that edition
- **THEN** the sender verifies the destination and retains the actual Telegram outcome
- **AND** the isolated agent never receives the bot credential

#### Scenario: Repeat or ambiguous delivery
- **WHEN** research sees previously published source items or a send lacks certain acknowledgement
- **THEN** published sources are not proposed as new items and delivery uncertainty remains explicit
- **AND** existing Cricket group behavior is preserved

#### Scenario: Initial activation boundary
- **WHEN** source implementation and preview are ready
- **THEN** unattended scheduling remains disabled pending owner review and confirmation of the publication hour
