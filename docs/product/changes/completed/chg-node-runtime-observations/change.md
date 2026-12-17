---
id: CHG-NODE-RUNTIME-OBSERVATIONS
type: product-change
title: 'Observe scoped node and runtime inventory through enrolled gateways'
status: applied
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

On 2026-12-17 the owner explicitly approved this explained scope and authorized
incorporating it into the product model to continue implementation: "apruebo este
alcance" and "te autorizo a incorporarlo al modelo del producto". Node Home is
the first target; the first delivery is read-only host and selected runtime
observation, with per-node certificates and central plus node-local permissions.
Rust is the selected implementation direction. Home Assistant retains its private
connectors. Project-quality services are outside this delivery and need no further
integration work here. This authorization covers local product apply and source
implementation, not a remote installation, live grant change or mutation.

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

Remote installation, real grant changes, mutations, arbitrary commands, Docker
administration, application business APIs, Home Assistant entity reads/actions,
DomusMind household integration and project-quality reporting. Existing HA connections
and household authorization retain their own contracts and delivery tracks.

