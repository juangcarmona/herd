---
id: CHG-SHEPHERD-HOME-ASSISTANT-READS
type: product-change
title: Resolve household sensors through scoped Home Assistant reads
status: applied
base-revision: '2064c9afd544be64e795be1c2f22a6f6a5ed2838'
operations:
  add:
    - UC-QUERY-HOME-SENSOR
    - BR-HOME-SENSOR-IDENTITY
    - FR-HOME-SENSOR-LOOKUP
    - FR-HOME-ENTITY-STATE
    - SB-HOME-ROOM-QUERY
    - SB-HOME-AREA-OVERRIDE
    - SB-HOME-AMBIGUOUS-ROOM
    - SB-HOME-SCOPE-DENIAL
    - SB-HOME-UNAVAILABLE-STATE
  modify: []
  remove: []
---

## Problem

An operator can assign a sensor to a room in Home Assistant, yet Shepherd cannot
resolve a room question from its current observations. The scoped adapter omits
names, areas and entity identifiers, and cached values lack individual sample
timestamps. A successful read therefore cannot answer a living-room question.

## Intended Product Outcome

Shepherd can find permitted household sensors by house, room and measured property,
then read one identified entity through the Home Assistant API. It reports source
identity, availability and time semantics without requiring the operator to supply
an entity identifier or requiring a second persistent household catalogue.

## Rationale

The owner selected the API and endorsed tools appropriate to each specialist after
a bounded live diagnostic. That diagnostic completed two model calls and two
successful reads; both tools returned the same seven-device projection with zero
name, room or entity fields. This is a data/tool contract gap, rather than evidence
that a general memory service or a larger prompt is needed.

This proposal expresses that selected direction as complete future-state artifacts.
The diagnostic's raw prompts, responses, IDs and household inventory remain private.
The owner approved these nine artifacts and explicitly authorized local apply and
implementation on 2026-12-12 after reviewing PR #17's concrete contract. This
decision does not activate a live connection, expand runtime grants or authorize deployment.

## Affected Product Areas

One specialist assessment journey in Infrastructure Observability. Existing kernel
identity, independent grants, finite execution and evidence-provenance rules remain
applicable. The nine additions do not alter collaboration or conversation memory.

## Open Questions

Product approval and local apply authorization are recorded above. Live API
authentication, approved entity scope and a trusted
transport must be provisioned by the operator before live acceptance; no credential
or Home Assistant user is inferred from the existing SSH observer.

## Product Acceptance

Review the proposed living-room, entity-area override, ambiguous-room, denied-scope
and unavailable-state examples. The intended journey must identify a permitted
sensor through Home Assistant's room assignments, fetch its state, disclose its
time semantics and ask for clarification when identity remains ambiguous.

The technical candidate and verification plan are in
[the architecture proposal](../../../../architecture/05-building-block-view/shepherd-home-assistant-reads.md).
The owner approved these cases and explicitly authorized local apply and
implementation. ProductShape has materialized the nine artifacts. Implementation
checks and actual verification are recorded separately from live activation.

## Out of Scope

Device actuation, HVAC changes, camera/media access, MCP, a persistent duplicate
catalogue, general semantic memory, Owl orchestration, other specialists' tools,
Home Assistant upgrades, new remote runtimes and automatic deployment. Local apply
and implementation do not promote the candidate or change live operator grants.
