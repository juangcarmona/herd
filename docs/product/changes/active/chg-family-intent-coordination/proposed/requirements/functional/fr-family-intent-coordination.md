---
id: FR-FAMILY-INTENT-COORDINATION
type: functional-requirement
title: Coordinate typed family chat intents under current authority
status: draft
derived-from:
  - UC-COORDINATE-FAMILY-INTENT
verification:
  - id: FAMILY-INTENT-AUTHORITY
    scenario: A proposed action cannot choose its actor or widen access. An accepted duplicate produces at most one domain effect.
  - id: FAMILY-INTENT-CLARIFICATION
    scenario: An ambiguous eight o'clock event receives an in-chat 08:00 or 20:00 clarification. An explicit request preserves the stated time.
  - id: FAMILY-INTENT-CATALOG
    scenario: A misspelled shopping request can create a named list. The authorized active catalog includes empty lists and distinguishes denial from absence.
  - id: FAMILY-INTENT-EVIDENCE
    scenario: Agenda grouping preserves empty authorized members, sensor lookup follows the authorized site and room, and partial menu evidence retains its coverage.
---

## Requirement

Herd MUST interpret admitted turns into a typed proposal, a focused clarification or an explicit unsupported or unavailable result. Authority MUST come from current external admission and independent tool grants. DomusMind MUST own household actions, confirmation, idempotency, domain results and delivery checks. Family turn content MUST remain outside operator Pack history and telemetry.

## Rationale

Members can continue a household conversation without relying on fixed keywords, guessed permissions or invented success.
