---
id: CHG-SHEPHERD-DOMUS-AGENDA
type: product-change
title: Read selected child agendas through Shepherd
status: applied
base-revision: c8f3f291cd9b43f3166176e3c5c396cb235d01da
operations:
  add:
    - UC-READ-CHILD-AGENDA
    - FR-DELEGATED-CHILD-AGENDA
  modify: []
  remove: []
---

## Problem

Shepherd cannot answer a selected children's agenda question through the
household's explicitly delegated DomusMind grant. A reachable deployment alone
does not supply consent, authority or verified connector interoperability.

## Intended Product Outcome

A kernel-authenticated Shepherd identity resolves only the children selected by
an adult and reads their permitted events through a revocable read-only grant.
It distinguishes an empty successful result from denied or unavailable access.

## Rationale

On 2026-12-13, the owner explicitly approved and authorized applying this narrow
read-only product contract, the limited in-process OAuth pilot and Europe/Madrid
as the official household timezone. This approval does not grant adult consent,
select children, accept the broader MCP/write roadmap or certify deployment.

## Affected Product Areas

Scoped read-only specialist assessments, independently granted authority, private
connector credentials and source-backed operator answers.

## Open Questions

Adult consent and child selection must occur through the authenticated private
DomusMind flow. Implementation, private transport, actual household configuration,
real reading and revocation retain their separate verification requirements.

## Product Acceptance

With approved scope, verified HTTPS, exact independent grants and adult consent,
Shepherd answers an explicit selected-child agenda question. Revocation cuts the
next read. A read grant cannot authorize a household write or another member.

## Out of Scope

Household writes, parent impersonation, fictitious family membership, human
password reuse, generic HTTP tools, unattended activation, model-server changes,
and changes to another product's accepted baseline.
