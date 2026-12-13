<!-- pdac-scope: cited -->

## ADDED Requirements

### Requirement: Required skills reach every model request

The system SHALL validate per-agent required skill selections from the trusted
pinned operational catalog and include their complete instruction bodies before
every actual model request through the native framework integration.

<!-- pdac:cite id="UC-CONFIGURE-AGENT-SKILLS" digest="sha256:bd9b57e0105a44d9fec380d2a6eb4b26ceb08d40048cb46bd65253b3c15968c6" -->
<!-- pdac:cite id="FR-AGENT-SKILL-BINDINGS" digest="sha256:cf53bbfabe90b4870f10ae128bdb7fd5294d3d3b8d828aa6a2abdacae43b59a6" anchor="REQUIRED-CONTEXT" -->
<!-- pdac:cite id="BR-KERNEL-IDENTITY" digest="sha256:401c53202b45395785dd533a7d3a5a309b9b439efe8b5e5cba16abbd27fa86bc" -->
<!-- pdac:cite id="BR-EXACT-GRANTS" digest="sha256:3c591f61727c3379805e3ed2c9b40294d3c17fca58a5dbb226f5209d42ce3fe8" -->
<!-- pdac:cite id="BR-BOUNDED-EXECUTION" digest="sha256:396fefadab6ad5d5b4e12c0746db5cfa60fc2043d270d5ab90beb49457684c5d" -->
<!-- pdac:cite id="BR-DEFINITION-NO-GRANTS" digest="sha256:199793379371b12ab40612025350cb5a44c2817ecba78a9b456647909e884059" -->

#### Scenario: Model continuation after a tool call
- **GIVEN** an agent with a valid required writing skill
- **WHEN** the model requests a tool and receives its result
- **THEN** the next model request still includes the full required instruction body
- **AND** absence of bindings preserves existing agent behavior

### Requirement: Selected optional skills load progressively within bounds

The system SHALL advertise optional skill metadata and provide bounded native
loading of only the authenticated agent's selected skill bodies and non-executable
resources, without mounting the full catalog or executing scripts.

<!-- pdac:cite id="UC-CONFIGURE-AGENT-SKILLS" digest="sha256:bd9b57e0105a44d9fec380d2a6eb4b26ceb08d40048cb46bd65253b3c15968c6" -->
<!-- pdac:cite id="FR-AGENT-SKILL-BINDINGS" digest="sha256:cf53bbfabe90b4870f10ae128bdb7fd5294d3d3b8d828aa6a2abdacae43b59a6" anchor="OPTIONAL-LOADING" -->
<!-- pdac:cite id="BR-KERNEL-IDENTITY" digest="sha256:401c53202b45395785dd533a7d3a5a309b9b439efe8b5e5cba16abbd27fa86bc" -->
<!-- pdac:cite id="BR-EXACT-GRANTS" digest="sha256:3c591f61727c3379805e3ed2c9b40294d3c17fca58a5dbb226f5209d42ce3fe8" -->
<!-- pdac:cite id="BR-BOUNDED-EXECUTION" digest="sha256:396fefadab6ad5d5b4e12c0746db5cfa60fc2043d270d5ab90beb49457684c5d" -->
<!-- pdac:cite id="BR-DEFINITION-NO-GRANTS" digest="sha256:199793379371b12ab40612025350cb5a44c2817ecba78a9b456647909e884059" -->

#### Scenario: Selected and unselected resources
- **GIVEN** a selected optional skill and other unselected catalog entries
- **WHEN** native load_skill or read_skill_resource runs
- **THEN** only selected bounded content is available
- **AND** unselected skills, traversal, executable scripts and exhausted read budgets are rejected

### Requirement: Binding validation preserves independent authorization

The system SHALL reject missing, unknown, corrupt, duplicated and oversized declared
skills before execution and report malformed definition edits, while preserving
independent capability grants and existing unbound agent behavior.

<!-- pdac:cite id="UC-CONFIGURE-AGENT-SKILLS" digest="sha256:bd9b57e0105a44d9fec380d2a6eb4b26ceb08d40048cb46bd65253b3c15968c6" -->
<!-- pdac:cite id="FR-AGENT-SKILL-BINDINGS" digest="sha256:cf53bbfabe90b4870f10ae128bdb7fd5294d3d3b8d828aa6a2abdacae43b59a6" anchor="FAIL-CLOSED" -->
<!-- pdac:cite id="BR-KERNEL-IDENTITY" digest="sha256:401c53202b45395785dd533a7d3a5a309b9b439efe8b5e5cba16abbd27fa86bc" -->
<!-- pdac:cite id="BR-EXACT-GRANTS" digest="sha256:3c591f61727c3379805e3ed2c9b40294d3c17fca58a5dbb226f5209d42ce3fe8" -->
<!-- pdac:cite id="BR-BOUNDED-EXECUTION" digest="sha256:396fefadab6ad5d5b4e12c0746db5cfa60fc2043d270d5ab90beb49457684c5d" -->
<!-- pdac:cite id="BR-DEFINITION-NO-GRANTS" digest="sha256:199793379371b12ab40612025350cb5a44c2817ecba78a9b456647909e884059" -->
<!-- pdac:cite id="UC-CONFIGURE-AGENT-SKILLS" digest="sha256:bd9b57e0105a44d9fec380d2a6eb4b26ceb08d40048cb46bd65253b3c15968c6" -->
<!-- pdac:cite id="FR-AGENT-SKILL-BINDINGS" digest="sha256:cf53bbfabe90b4870f10ae128bdb7fd5294d3d3b8d828aa6a2abdacae43b59a6" anchor="INDEPENDENT-GRANTS" -->
<!-- pdac:cite id="BR-KERNEL-IDENTITY" digest="sha256:401c53202b45395785dd533a7d3a5a309b9b439efe8b5e5cba16abbd27fa86bc" -->
<!-- pdac:cite id="BR-EXACT-GRANTS" digest="sha256:3c591f61727c3379805e3ed2c9b40294d3c17fca58a5dbb226f5209d42ce3fe8" -->
<!-- pdac:cite id="BR-BOUNDED-EXECUTION" digest="sha256:396fefadab6ad5d5b4e12c0746db5cfa60fc2043d270d5ab90beb49457684c5d" -->
<!-- pdac:cite id="BR-DEFINITION-NO-GRANTS" digest="sha256:199793379371b12ab40612025350cb5a44c2817ecba78a9b456647909e884059" -->

#### Scenario: Invalid edit or stale catalog
- **WHEN** an edit declares an invalid binding or its trusted catalog content is missing or corrupt
- **THEN** definition diagnostics or startup failure prevent execution with silent missing guidance

#### Scenario: Dolphin migration
- **WHEN** Dolphin changes from static writing composition to a required native skill binding
- **THEN** its mission and output contract remain and the writing body reaches model requests
- **AND** no new capability, credential, publication or scheduling permission is granted
