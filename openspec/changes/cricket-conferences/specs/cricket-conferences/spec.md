<!-- pdac-scope: cited -->

## ADDED Requirements

### Requirement: Bounded conference research and retained recommendations

The system SHALL collect bounded public CFP evidence, evaluate verified candidates
with Cricket's independently scoped identity and retain supported recommendations.

<!-- pdac:cite id="FR-CRICKET-CONFERENCE-NOTICES" digest="sha256:43803b0e11247063f0bf60f61b1ff8c83ad914463d3316fc68ee55bd3d8442c6" -->

#### Scenario: Source-linked recommendation
- **GIVEN** a private speaker profile and an open primary CFP
- **WHEN** the nightly research runs within its source and inference budgets
- **THEN** a supported candidate can enter the retained outbox with its primary deadline and URL
- **AND** model output cannot select an unknown candidate, endpoint or action

#### Scenario: Failed or empty research
- **WHEN** sources or analysis fail
- **THEN** the run is not recorded as successful empty research and a daytime failure alert remains eligible
- **AND** a valid empty result produces no fabricated opportunity

### Requirement: Daytime notices and persistent decisions

The system SHALL notify only still-open supported CFPs during configured daytime
hours and retain deduplication and dismissals across research runs.

#### Scenario: Repeated research or closed CFP
- **WHEN** the same opportunity is researched again or its primary CFP closes
- **THEN** no duplicate unchanged notice or closed opportunity is published

#### Scenario: Quiet hours, retry and private target
- **WHEN** delivery runs at night, Telegram fails or the paired group becomes public
- **THEN** it publishes nothing outside the allowed window or private destination
- **AND** failed delivery remains distinguishable from accepted delivery
