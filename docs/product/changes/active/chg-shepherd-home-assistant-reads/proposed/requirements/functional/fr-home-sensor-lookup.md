---
id: FR-HOME-SENSOR-LOOKUP
type: functional-requirement
title: Find permitted sensors for a household question
status: draft
derived-from:
- UC-QUERY-HOME-SENSOR
- BR-HOME-SENSOR-IDENTITY
verification:
- scenario: A living-room temperature lookup returns only permitted matching entities with resolved room metadata.
- scenario: Conflicting room names or multiple matching sensors remain explicitly ambiguous.
---

## Requirement

The product MUST let Shepherd query permitted sensors by house, room and measured
property through the Home Assistant API. Results MUST retain house, entity ID,
device ID when available, display name, effective room and assignment source.
Result limits, incomplete coverage and source failures MUST be explicit. A lookup
MUST NOT expose entities outside the independent operator scope.

## Rationale

Return the evidence needed for the question instead of placing the whole household
inventory in every model request or requiring a persistent duplicate catalogue.
