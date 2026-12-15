---
id: CHG-SHEPHERD-HOME-ASSISTANT-SKILL
type: product-change
title: Give Shepherd reusable Home Assistant guidance
status: applied
base-revision: '8b3f4a2b030c13336a354530d25d94f96f761acd'
operations:
  add:
    - FR-SHEPHERD-HOME-ASSISTANT-SKILL
  modify: []
  remove: []
---

## Problem

Shepherd needs reusable Home Assistant guidance for room-based readings and device
requests. Repeating the procedure in its mission makes the method difficult to
select, version and qualify independently of its DomusMind responsibilities.

## Intended Product Outcome

Shepherd receives required first-party Home Assistant guidance through the existing
native per-agent skill mechanism. The method uses authoritative room assignments,
resolves ambiguous targets, distinguishes current state from cached observations,
and reports whether an intended change was executed and verified. Missing action
tools or grants remain explicit. The original shared operational pin is preserved.

## Rationale

On 2026-12-14 Juan requested creating and testing this Home Assistant skill after
reviewing the proposed reading and management workflow. This change records that
requested scope for review. It does not record approval of new device operations,
unattended credential provisioning, remote deployment or a wider DomusMind contract.
Juan subsequently requested an alternative to terminal provisioning from his
mobile. The supervised authorization handoff uses Home Assistant's own login,
stages a gateway-only refresh credential and preserves the existing agent read
scope. It does not activate the runtime or enable device actions.

## Approval and Apply Authority

On 2026-12-14/15 the owner confirmed the proposed work and requested end-to-end implementation and local delivery of the pack epic, approving the related mobile household connection flow. Together with the earlier explicit request to create and test Shepherd's Home Assistant skill, this authorizes this narrow native guidance requirement and its ProductShape apply. This records the actual chat decision; it does not invent provider login, adult consent, device-action authority or approval of the broader Council proposal.

## Affected Product Areas

Per-agent skill selection and Shepherd's existing household sensor workflow.

## Open Questions

Actual Home Assistant credentials remain an operator-provisioning prerequisite.
A real device action needs its own typed implementation and exact authorized target.

## Product Acceptance

Required guidance reaches every model request, including tool continuations.
A unique permitted sensor supports a reading; ambiguous identities require
clarification. With read-only tools, a device change is explicitly not executed.
A source error produces no invented reading. Selection grants no new capabilities.

## Out of Scope

New action adapters or approval protocols, physical actuation, policy expansion,
credential discovery, shared-catalog upgrades, DomusMind writes and schedules.
