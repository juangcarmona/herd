---
id: CHG-NODE-RUNTIME-OBSERVATIONS
type: product-change
title: 'Observe scoped node and runtime inventory through enrolled gateways'
status: draft
base-revision: 'c41eb90fec8381073203130892ad79629d334314'
operations:
  add:
    - UC-NODE-RUNTIME-OBSERVATIONS
    - FR-NODE-RUNTIME-OBSERVATIONS
  modify: []
  remove: []
---

## Problem

Agents can read scoped observations, but the definition does not yet describe an
enrolled remote node supplying its own host and selected runtime inventory.
Operators need to distinguish deployed instances, their execution mechanisms and
fresh evidence across four machines without giving agents personal SSH access.

## Intended Product Outcome

An independently authorized caller can obtain source-bound observations of a
specific enrolled node and its permitted runtime instances. Each instance retains
its logical service, node and runtime identity; production and development remain
distinct. Missing, stale or unavailable evidence remains explicit.

## Rationale

The owner corrected Herd #42 on 2026-12-17 and approved the explained direction
with "OK, perfecto" before requesting Luna agents to continue. This records
directional intent, not approval of these newly authored artifacts or permission
to apply them. The previous SonarQube API adapter confused project-quality
integration with infrastructure observation. SonarQube analysis belongs to
Lighthouse and Lighthouse Control Center; a node can observe its runtime like
other explicitly selected containers or services. Rust is the selected gateway
implementation direction, while the product contract remains about outcomes.

## Affected Product Areas

Infrastructure observability, independently granted reads and edge observations.
Existing rules for exact grants, evidence provenance and bounded execution remain
unchanged. No mutation exception or agent identity mechanism is changed.

## Open Questions

The concrete node enrollment, certificate issuance/renewal/revocation authority,
offline authority limits, runtime projection privilege boundary and bounded
retention/replay window require architecture review before production delivery.
Byte limits, deadlines and observation intervals must be explicit in that design;
this candidate invents no service-level thresholds.

## Product Acceptance

A reviewer can follow one permitted remote host/runtime read and a wrong-node or
ungranted-resource denial. Two instances of the same service remain distinct.
An unavailable runtime source is unknown, not an empty healthy inventory. A
disconnected node's samples retain their original age. Container/process state
does not imply application readiness, runner eligibility or project quality.

## Out of Scope

Applying this proposal, accepting ADRs, remote installation, real grant changes,
mutations, arbitrary commands, Docker administration, application business APIs,
Home Assistant entity reads/actions, DomusMind household integration, SonarQube
project analysis and Lighthouse Control Center reporting. Existing HA connections
and household authorization retain their own contracts and delivery tracks.

