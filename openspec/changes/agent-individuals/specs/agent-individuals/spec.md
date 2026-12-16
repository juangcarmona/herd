<!-- pdac-scope: cited -->
<!-- pdac:cite id="FR-AGENT-INDIVIDUAL-CATALOG" digest="sha256:17e00defe98cbc9907d47d49b0e308fb26c2a84ec9d2fe3f3165c96cd9b55afc" -->
<!-- pdac:cite id="UC-MANAGE-AGENT-INDIVIDUAL" digest="sha256:5312f82065419aab6f3ca465566be1310298a8e2b8f9a6bd68883060322b19f4" -->

## ADDED Requirements

### Requirement: Named individuals of a shared species

The system SHALL distinguish an immutable individual ID from editable display name, animal species, optional exact starting profile version and personality. Saving SHALL NOT deploy or grant permissions.

#### Scenario: Two suricatas

- **WHEN** an operator saves Suri and Vigía with the same species and different IDs and personalities
- **THEN** both individuals survive restart with independent definitions and no implied source grants

### Requirement: Versioned profile and voice snapshots

Publishing a profile SHALL retain earlier versions. Selecting a profile SHALL copy a starting definition. Species voice and individual presentation SHALL be saved with the draft and become runtime instructions only through separate activation.

#### Scenario: Profile update leaves individuals unchanged

- **WHEN** the operator publishes a newer version of an existing profile or changes a species default
- **THEN** existing individuals retain their saved definitions, version references and personality

### Requirement: Safe durable catalog lifecycle

The catalog SHALL reject stale updates and identity renames. Archive and restore SHALL preserve undeployed individual IDs and data. A deployed or pending agent SHALL require supervised retirement before archival.

#### Scenario: Archive and restore a draft

- **WHEN** an operator archives an undeployed individual and reloads the console
- **THEN** the individual remains inspectable and reserved, activation and editing are refused until restoration, and retained history is preserved

### Requirement: Validated SQLite catalog migration

A successful migration SHALL preserve legacy active allocations, drafts and independent policy while retaining the original JSON recovery source. Established database corruption or an unsupported schema SHALL fail closed without falling back to JSON.

#### Scenario: Existing catalog imports once

- **WHEN** a valid legacy catalog is first opened and later the old JSON changes
- **THEN** SQLite remains authoritative and preserves all post-migration edits
