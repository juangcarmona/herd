---
id: CHG-COLLABORATIVE-HERD
type: product-change
title: A society of specialized agents under shared governance
status: draft
base-revision: 6aba44b7f0af9718e7388dcfddafbd3d752e6ee9
operations:
  add:
  - ACT-MISSION-COORDINATOR
  - ACT-INFRASTRUCTURE-ACTUATOR
  - ACT-EXTERNAL-AGENT
  - BC-DIRECTORY
  - BC-COMMUNICATION
  - BC-MISSIONS
  - BC-KNOWLEDGE
  - BC-INCIDENTS
  - BC-EVALUATION
  - TERM-MISSION
  - TERM-COUNCIL
  - TERM-HYPOTHESIS
  - BR-KNOWLEDGE-CLASSIFICATION
  - BR-NO-CIRCULAR-AUTOMATION
  - UC-BOUNDED-COUNCIL
  - FR-FIRST-COUNCIL
  modify: []
  remove: []
---

## Problem

Independent specialist consoles do not yet provide durable authenticated collaboration, shared missions or Council evaluation.

## Intended Product Outcome

A proposed collaborative product direction and first read-only Hawk-to-Spider investigation, followed by a bounded Council.

## Rationale

The owner requested a living product developed through Lighthouse while preserving functional software and the current security boundary.

## Affected Product Areas

See the explicit artifact operations above. The owner direction is summarized in docs/engineering/herd-direction.md; the raw instruction document remains outside the repository.

## Open Questions

The owner authorized implementing the narrow read-only trusted-LAN contract in #4.
CHG-TRUSTED-LAN-INVESTIGATION was applied through ProductShape; its nineteen IDs
are canonical on this candidate. This future change now adds only the remaining
sixteen artifacts. Existing operator/specialist identities and accepted narrow
rules are reused. Broader mission/Council/knowledge intent remains draft and
unapproved, with separate live grants and operational qualification.

## Product Acceptance

Review the remaining complete future-state artifacts against the applied narrow
baseline before a future approval/apply. This draft grants no implementation,
Council, deployment or infrastructure authority.

## Out of Scope

The narrow contract is not re-added or re-approved here. No merge, deployment,
real-model qualification, remote installation or mutation is authorized by this draft.

## Narrow baseline rebase

Removed the nineteen overlapping add operations and proposed copies after native
apply, preserving their canonical IDs and references. TERM-MESSAGE remains owned
by Commons as approved for the narrow slice; a later language-boundary change
requires an explicit modify operation rather than a duplicate definition.

The base revision is the committed native-apply checkpoint `6aba44b7f0af9718e7388dcfddafbd3d752e6ee9`, containing the fifty-nine canonical artifacts. Native validation passes with no errors; existing modeling warnings remain visible.

## Delivery tracking

<https://github.com/juangcarmona/herd/issues/2>
