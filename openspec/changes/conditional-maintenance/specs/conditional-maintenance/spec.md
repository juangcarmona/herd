<!-- pdac-scope: cited -->
<!-- pdac:cite id="FR-CONDITIONAL-MAINTENANCE" digest="sha256:587951fe3807efcc60df557c41e1fbe95b9e321cf8c387f543a5e7bcf6f58aef" -->
<!-- pdac:cite id="UC-CONDITIONAL-MAINTENANCE" digest="sha256:b433ab3b7a0c0435abf322affa697748b4b1bfe2e388105e946d3d3a33e7d8d6" -->
<!-- pdac:cite id="BR-CONDITIONAL-CLEANUP" digest="sha256:3e95eb0ae7b5c9510df50c64c41f53e2467ae1057f0d51ee03e9c52b0949b709" -->
<!-- pdac:cite id="CON-NO-REAL-MUTATION" digest="sha256:2ea91f19a423f6298c1891bbb634204b5d14946fca0eb12b1b8c28981c72a6c4" -->
<!-- pdac:cite id="BR-EXACT-GRANTS" digest="sha256:3c591f61727c3379805e3ed2c9b40294d3c17fca58a5dbb226f5209d42ce3fe8" -->
<!-- pdac:cite id="BR-BOUNDED-EXECUTION" digest="sha256:396fefadab6ad5d5b4e12c0746db5cfa60fc2043d270d5ab90beb49457684c5d" -->
<!-- pdac:cite id="BR-EVIDENCE-PROVENANCE" digest="sha256:6a6fbbebe59411ccde57935fa845b6fb2bfe96b642be8da9b50c312ec1774342" -->

## ADDED Requirements

### Requirement: Cheap local monitoring and incident-driven assessment

The system SHALL sample local pressure every minute without invoking a model, remote probes or the network collector. Only a new or worsening incident under deduplication and cooldown SHALL admit a bounded Suri assessment. The independent network collector SHALL run every thirty minutes and the daily Suri summary SHALL remain unchanged.

<!-- pdac:cite id="FR-CONDITIONAL-MAINTENANCE" digest="sha256:587951fe3807efcc60df557c41e1fbe95b9e321cf8c387f543a5e7bcf6f58aef" -->
<!-- pdac:cite id="UC-CONDITIONAL-MAINTENANCE" digest="sha256:b433ab3b7a0c0435abf322affa697748b4b1bfe2e388105e946d3d3a33e7d8d6" -->
<!-- pdac:cite id="BR-CONDITIONAL-CLEANUP" digest="sha256:3e95eb0ae7b5c9510df50c64c41f53e2467ae1057f0d51ee03e9c52b0949b709" -->
<!-- pdac:cite id="CON-NO-REAL-MUTATION" digest="sha256:2ea91f19a423f6298c1891bbb634204b5d14946fca0eb12b1b8c28981c72a6c4" -->
<!-- pdac:cite id="BR-EXACT-GRANTS" digest="sha256:3c591f61727c3379805e3ed2c9b40294d3c17fca58a5dbb226f5209d42ce3fe8" -->
<!-- pdac:cite id="BR-BOUNDED-EXECUTION" digest="sha256:396fefadab6ad5d5b4e12c0746db5cfa60fc2043d270d5ab90beb49457684c5d" -->
<!-- pdac:cite id="BR-EVIDENCE-PROVENANCE" digest="sha256:6a6fbbebe59411ccde57935fa845b6fb2bfe96b642be8da9b50c312ec1774342" -->

#### Scenario: An ordinary tick is quiet

- **WHEN** fresh local measurements show no incident
- **THEN** no model request, Castor operation or Telegram notification is made

#### Scenario: Repeated pressure does not repeat assessment

- **WHEN** an incident remains unchanged during its suppression window
- **THEN** the retained incident is updated without another model assessment or duplicate unchanged notice

### Requirement: Independently authorized deterministic cleanup

The system SHALL admit Castor only when fresh pressure and eligible candidates under independent exact policy coincide. Castor SHALL use only fixed typed planning and cleanup operations authenticated by kernel principal with exact capability, node and resource grants. The caller and model SHALL NOT select paths, commands or policy.

<!-- pdac:cite id="FR-CONDITIONAL-MAINTENANCE" digest="sha256:587951fe3807efcc60df557c41e1fbe95b9e321cf8c387f543a5e7bcf6f58aef" -->
<!-- pdac:cite id="UC-CONDITIONAL-MAINTENANCE" digest="sha256:b433ab3b7a0c0435abf322affa697748b4b1bfe2e388105e946d3d3a33e7d8d6" -->
<!-- pdac:cite id="BR-CONDITIONAL-CLEANUP" digest="sha256:3e95eb0ae7b5c9510df50c64c41f53e2467ae1057f0d51ee03e9c52b0949b709" -->
<!-- pdac:cite id="CON-NO-REAL-MUTATION" digest="sha256:2ea91f19a423f6298c1891bbb634204b5d14946fca0eb12b1b8c28981c72a6c4" -->
<!-- pdac:cite id="BR-EXACT-GRANTS" digest="sha256:3c591f61727c3379805e3ed2c9b40294d3c17fca58a5dbb226f5209d42ce3fe8" -->
<!-- pdac:cite id="BR-BOUNDED-EXECUTION" digest="sha256:396fefadab6ad5d5b4e12c0746db5cfa60fc2043d270d5ab90beb49457684c5d" -->
<!-- pdac:cite id="BR-EVIDENCE-PROVENANCE" digest="sha256:6a6fbbebe59411ccde57935fa845b6fb2bfe96b642be8da9b50c312ec1774342" -->

#### Scenario: Pressure has no eligible candidates

- **WHEN** pressure exists but candidate validation rejects all files
- **THEN** no deletion occurs and the retained result identifies that cleanup could not safely act

#### Scenario: An approved expired generated fixture is removed

- **WHEN** current pressure exists and the deterministic policy admits an expired unused operator-owned generated fixture
- **THEN** bounded execution revalidates it, records actual effects and measures remaining pressure

### Requirement: Truthful results and bounded recovery

The system SHALL retain actual effects, remaining pressure, errors, uncertainty and notification status. Symlink, ownership, in-use, freshness, traversal and budget failures SHALL NOT become success. Interrupted possible effects SHALL NOT be blindly replayed. Telegram text SHALL use verified outcomes and meaningful transitions with deduplication.

<!-- pdac:cite id="FR-CONDITIONAL-MAINTENANCE" digest="sha256:587951fe3807efcc60df557c41e1fbe95b9e321cf8c387f543a5e7bcf6f58aef" -->
<!-- pdac:cite id="UC-CONDITIONAL-MAINTENANCE" digest="sha256:b433ab3b7a0c0435abf322affa697748b4b1bfe2e388105e946d3d3a33e7d8d6" -->
<!-- pdac:cite id="BR-CONDITIONAL-CLEANUP" digest="sha256:3e95eb0ae7b5c9510df50c64c41f53e2467ae1057f0d51ee03e9c52b0949b709" -->
<!-- pdac:cite id="CON-NO-REAL-MUTATION" digest="sha256:2ea91f19a423f6298c1891bbb634204b5d14946fca0eb12b1b8c28981c72a6c4" -->
<!-- pdac:cite id="BR-EXACT-GRANTS" digest="sha256:3c591f61727c3379805e3ed2c9b40294d3c17fca58a5dbb226f5209d42ce3fe8" -->
<!-- pdac:cite id="BR-BOUNDED-EXECUTION" digest="sha256:396fefadab6ad5d5b4e12c0746db5cfa60fc2043d270d5ab90beb49457684c5d" -->
<!-- pdac:cite id="BR-EVIDENCE-PROVENANCE" digest="sha256:6a6fbbebe59411ccde57935fa845b6fb2bfe96b642be8da9b50c312ec1774342" -->

#### Scenario: Execution is interrupted after a possible effect

- **WHEN** durable state cannot establish whether an admitted cleanup or send completed
- **THEN** the operation remains explicitly uncertain without automatic replay or a fabricated successful result

#### Scenario: Telegram accepts an outcome

- **WHEN** the existing paired-group API accepts a message derived from retained verified effects
- **THEN** the receipt records API acceptance and does not claim that a human read it
