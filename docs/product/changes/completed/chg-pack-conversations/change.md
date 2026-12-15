---
id: CHG-PACK-CONVERSATIONS
type: product-change
title: Continue conversations with Owl and the pack
status: applied
base-revision: 0fc825cf9fd266c5b3fa75cd6802965f84b26822
operations:
  add:
  - UC-PACK-CONVERSATION
  - UC-PACK-CONSULTATION
  - UC-PACK-QUESTION
  - UC-HOUSEHOLD-CONNECTION
  - UC-READ-ROUTINE
  - FR-PACK-CONTEXT
  - FR-OWL-CONSULTATION
  - FR-PACK-QUESTION
  - FR-PACK-PROGRESS
  - FR-HOUSEHOLD-CONNECTION-STATE
  - FR-CONFIRMED-READ-ROUTINE
  - FR-ROUTINE-OUTCOME
  modify: []
  remove: []
---

## Problem

Herd retains task results, but independent assessments do not yet provide a continuing conversation, a default interlocutor, resumable clarification or a shared routine lifecycle. Household connection setup and actual source readiness are difficult to distinguish from implemented tools.

## Intended Product Outcome

A persistent operator conversation with Owl, independently authorized specialist consultations, structured user questions and progress, browser-managed household connections, and confirmed read-only routines with explicit outcomes.

## Rationale

On 2026-12-14/15 the owner approved the six concepts presented after inspection of PlainConceptsPlatform/Pliny-Bot at 96b9c9fe2ab1331c803c17e097335cb408ca69fb and explicitly requested creation of the epic, overnight end-to-end implementation and local delivery, approving the proposed scope. This records the actual chat authorization for this bounded product delta and local apply; it is not an invented platform approval event or approval of the older broader Council proposal. Tracker: Herd #29, children #30 through #35.

## Affected Product Areas

Operator conversations, specialist collaboration, clarification, progress, source connection visibility and confirmed read-only routine outcomes. Existing task cards, native MAF skills, exact grants and compatibility applications are preserved.

## Open Questions

Provider login and family consent must be supplied in the provider UI when absent. Missing human interaction does not block implementing and qualifying the product flow against owned fixtures and does not count as actual household acceptance.

## Product Acceptance

Follow an authorized conversation through Owl, a specialist consultation, a user choice and a follow-up after reload/restart. Distinguish progress, waiting, partial, denied, failed, cancelled and uncertain outcomes. Configure a confirmed read-only routine with an explicit timezone and inspect news/no-news/failure results. Inspect actual connection prerequisites without exposing credentials. Keep review, CI, merge, deployment, actual source reading and revocation evidence separate.

## Out of Scope

HouseholdWrites, generic shell or remote administration, inference-service/model changes, unrelated unattended factory workers, automatic cross-person memory sharing and replacement of HA/DomusMind source authority. The broader CHG-COLLABORATIVE-HERD remains unapproved.
