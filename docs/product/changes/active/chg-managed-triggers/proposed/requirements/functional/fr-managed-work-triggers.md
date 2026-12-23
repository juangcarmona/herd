---
id: FR-MANAGED-WORK-TRIGGERS
type: functional-requirement
title: Control bounded manual runs and recurring schedules
status: draft
derived-from:
  - UC-MANAGE-WORK-TRIGGER
  - BR-BOUNDED-EXECUTION
verification:
  - id: PREVIEW-AND-PAUSE
    scenario: A new trigger starts disabled, preview makes no calls, and pause prevents future scheduled occurrences.
  - id: STABLE-OCCURRENCE
    scenario: A manual request and a scheduled occurrence remain distinct, and restart or handover cannot replay a claimed slot.
  - id: PUBLICATION-IS-SEPARATE
    scenario: A scheduled Dolphin research job may produce a draft while publication still requires selecting that edition.
  - id: AUDITABLE-NO-NEWS
    scenario: A fresh empty or unchanged eligible source leaves a reconstructible policy and work receipt with zero inference requests and no notification. A denied or unavailable read remains distinct.
---

## Requirement

The operator MUST be able to inspect a supported job's schedule owner, timezone,
next occurrence, last known outcomes and delivery policy. Herd MUST support
side-effect-free schedule preview, explicit enablement, pause, resume and a
separately identified manual run. Admission MUST use a durable occurrence
identity and a defined policy for overlaps, missed slots and uncertain work.
Trigger enablement MUST NOT confer source access or publication authority.

## Rationale

Scheduling becomes observable and reversible while retaining existing mission,
source and publication boundaries.
