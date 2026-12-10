---
id: CHG-COLLABORATIVE-HERD
type: product-change
title: A society of specialized agents under shared governance
status: draft
base-revision: 24264cee047e35f0d99185f7a5811440e5601414
operations:
  add:
  - ACT-MISSION-COORDINATOR
  - ACT-INFRASTRUCTURE-ACTUATOR
  - ACT-EXTERNAL-AGENT
  - BC-DIRECTORY
  - BC-COMMUNICATION
  - BC-COMMONS
  - BC-MISSIONS
  - BC-KNOWLEDGE
  - BC-INCIDENTS
  - BC-EVALUATION
  - TERM-CONVERSATION
  - TERM-MESSAGE
  - TERM-MISSION
  - TERM-COUNCIL
  - TERM-HYPOTHESIS
  - BR-COMMUNICATION-AUTHORITY
  - BR-DELEGATION-BUDGET
  - BR-DURABLE-EXCHANGE
  - BR-KNOWLEDGE-CLASSIFICATION
  - BR-HUMAN-CONTROL
  - BR-NO-CIRCULAR-AUTOMATION
  - UC-COLLABORATIVE-INVESTIGATION
  - UC-CANCEL-INVESTIGATION
  - UC-BOUNDED-COUNCIL
  - JRN-COLLABORATIVE-CONNECTIVITY
  - FR-AGENT-DIRECTORY
  - FR-AUTHENTICATED-DELEGATION
  - FR-DURABLE-CONVERSATION
  - FR-SHARED-INVESTIGATION-BUDGET
  - FR-CANCEL-COLLABORATION
  - FR-FIRST-COUNCIL
  - SB-DELEGATED-DENIAL
  - SB-RELOAD-HISTORY
  - SB-PARENT-BUDGET
  - SB-CANCEL-CHILD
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

The owner selected a read-only trusted-LAN first prototype on 2026-12-10, without a per-user confidentiality claim. Existing canonical Human Operator and Specialized Agent actors are reused. The broader mission/Council/knowledge evolution remains draft and unapproved. Exact communication grants for live operation require separate authorization; transient synthetic test grants may exercise the prototype. Rebased against local foundation checkpoint 24264cee047e35f0d99185f7a5811440e5601414 after inspecting the materialized model: all thirty-five operations add unique IDs and reuse canonical Human Operator/Specialized Agent references. This metadata rebase does not approve the future change or claim merge acceptance.

## Product Acceptance

The owner reviews the complete proposed artifacts, provenance and limitations. The narrow trusted-LAN prototype direction is authorized; the complete broader evolution is not approved. Validate this overlay before asking for approval; approval, apply, merge, implementation and deployment remain separate.

## Out of Scope

No product approval, baseline apply, merge, deployment, live model qualification, remote installation or real mutation. The collaboration draft is not implementation authority.

## Narrow prototype proposal relationship

CHG-TRUSTED-LAN-INVESTIGATION is the sole current proposed approval unit for #4.
It preserves nineteen prospective IDs from this draft and elaborates the smaller
trusted-LAN journey. This complete broader draft remains an unapproved future
alternative/envelope; its validation is not authorization to apply both overlays.
After approved narrow apply, rebase this draft against the actual resulting model,
remove overlapping add operations/proposed copies and resolve references through
canonical artifacts before any future approval/apply. Review the narrow change's
source-hash table and term ownership decision; no broader behavior is approved here.
