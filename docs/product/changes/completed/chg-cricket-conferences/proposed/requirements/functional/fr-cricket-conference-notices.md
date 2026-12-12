---
id: FR-CRICKET-CONFERENCE-NOTICES
type: functional-requirement
title: Deliver evidence-backed conference recommendations without duplicate notices
status: draft
derived-from:
- UC-FIND-CONFERENCE-CFPS
verification:
- scenario: Daily research retains an open source-linked CFP and queues a relevant talk suggestion.
- scenario: Repeated research, closed CFPs and dismissed opportunities do not generate duplicate or stale notices.
- scenario: Source or model failure is recorded separately from an empty successful result.
---

## Requirement

The product MUST let Cricket discover public CFPs on a configured daily schedule,
compare verified source evidence with an operator-reviewable profile, and retain
source-linked recommendations. It MUST check that the primary CFP is still open
before notification and retain the closing instant with timezone semantics.
It MUST distinguish suggestions from verified logistics and keep unspecified
travel, availability and language constraints explicit. Repeated research MUST
deduplicate notices for the same opportunity and unchanged closing instant.
Dismissal MUST survive future research. Normal delivery MUST respect configured
quiet hours. Failed research MUST remain distinct from a successful empty result.
Cricket MUST NOT submit applications or acquire unrelated runtime permissions.

## Rationale

Make daily discovery useful while preserving operator control and source evidence.
