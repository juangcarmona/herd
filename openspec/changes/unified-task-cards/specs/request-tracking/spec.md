<!-- pdac-scope: cited -->

## ADDED Requirements

### Requirement: Durable public request history

The system SHALL retain public individual requests before inference, bind writes
to the authenticated execution owner and retain terminal results across reload
and restart, separately from telemetry and private reasoning.

<!-- pdac:cite id="FR-REQUEST-TRACKING" digest="sha256:ce4e2b4ef3fcd19447dfe2f23192e7729313673640146a125f8e72a9d6a6ef89" -->
<!-- pdac:cite id="UC-CONSULT-AGENT" digest="sha256:b61a315d8a7ad582ae248357a06053ac2b3f2673afcf304aa07bf3387e08f538" -->
<!-- pdac:cite id="BR-KERNEL-IDENTITY" digest="sha256:401c53202b45395785dd533a7d3a5a309b9b439efe8b5e5cba16abbd27fa86bc" -->

#### Scenario: Recover a query in a new browser session
- **WHEN** a query returns a public response
- **THEN** a fresh browser can load the same record from the shared operator history
- **AND** reading history invokes no model or observation tool

#### Scenario: Interrupted or unavailable history
- **WHEN** a recorded active query is interrupted by gateway restart
- **THEN** its retained status is uncertain and no work is automatically replayed
- **AND** full or unavailable durable storage prevents a new query from reaching inference

### Requirement: Truthful readable result cards

The system SHALL use consistent cards for public requests, retain truthful missing
data and usage states, and render bounded rich text without executing model HTML.

<!-- pdac:cite id="FR-REQUEST-TRACKING" digest="sha256:ce4e2b4ef3fcd19447dfe2f23192e7729313673640146a125f8e72a9d6a6ef89" -->

#### Scenario: Partial result and readable records
- **WHEN** a result has incomplete evidence or supporting Markdown records
- **THEN** the card preserves its actual outcome and presents the conclusion before detail
- **AND** model HTML remains literal text and unknown measurements are not zero
