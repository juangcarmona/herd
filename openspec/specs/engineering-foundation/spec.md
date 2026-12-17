<!-- pdac-scope: cited -->

# engineering-foundation Specification

## Purpose
Keep Herd's product, architecture and delivery authorities reproducibly verified while preserving the original operational runtime and its pinned skills.

## Requirements

### Requirement: Reproducible foundation verification
The repository SHALL provide one verification entry point that runs the installed Lighthouse, ProductShape, OpenSpec, ArcShape and existing bounded runtime checks and fails when an applicable check fails.

#### Scenario: An applicable check fails
- **WHEN** a selected authority or runtime check returns a failing exit status
- **THEN** the repository verification command returns a failure
- **AND** unavailable evidence is not reported as a pass

### Requirement: Separate engineering and runtime methods
The compatibility runtime SHALL retain the original pinned operational catalog and SHALL exclude Lighthouse-only engineering methods from build and publish outputs.

#### Scenario: Lighthouse adds repository methods
- **WHEN** the installed Lighthouse projection adds its engineering methods
- **THEN** the compatibility package contains exactly the original eighteen operational methods
- **AND** the skill verifier validates the original hashes and the exact owned engineering hashes

#### Scenario: A method is tampered or unowned
- **WHEN** a pinned method changes or an unowned file is added
- **THEN** the skill integrity verifier fails

### Requirement: Preserve product approval boundaries
The engineering adoption SHALL leave recovered and future product candidates outside the accepted model until the required human approval and explicit apply.

#### Scenario: A recovered candidate validates
- **WHEN** CHG-INITIAL passes structural validation
- **THEN** its candidates remain under the proposed directory
- **AND** no approval, apply, merge, runtime qualification or deployment is inferred


## Product authority

These canonical artifacts were materialized by the owner-approved local apply of CHG-INITIAL. Merge acceptance and runtime delivery remain separate.

<!-- pdac:cite id="CON-INFRASTRUCTURE-INDEPENDENCE" digest="sha256:ff69f3f7c95a39b0623a28368de9e4da8d3c3baa1260315327bbbbeda432608d" -->
<!-- pdac:cite id="CON-NO-REAL-MUTATION" digest="sha256:2ea91f19a423f6298c1891bbb634204b5d14946fca0eb12b1b8c28981c72a6c4" -->
<!-- pdac:cite id="BR-DEFINITION-NO-GRANTS" digest="sha256:199793379371b12ab40612025350cb5a44c2817ecba78a9b456647909e884059" -->

The later owner-approved conditional-maintenance exception is defined in
CHG-CONDITIONAL-MAINTENANCE and [ADR 012](../../../docs/architecture/09-architecture-decisions/012-conditional-maintenance.md). It does not grant this document's engineering or read-only collaboration workflow any cleanup authority.
