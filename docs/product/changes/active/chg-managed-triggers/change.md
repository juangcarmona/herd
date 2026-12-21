---
id: CHG-MANAGED-TRIGGERS
type: product-change
title: Manage triggers for bounded Herd work
status: draft
base-revision: 44a9cdccf2726ace0ff37a26ab63a0e391f5e5f1
operations:
  add:
    - UC-MANAGE-WORK-TRIGGER
    - FR-MANAGED-WORK-TRIGGERS
  modify: []
  remove: []
---

## Problem

Pack routines, Cricket timers and supervised Dolphin commands expose different
controls. Operators cannot inspect or change their scheduling and delivery
policies in one place.

## Intended Product Outcome

An operator can see what initiates work, inspect the next occurrence, preview
a change, run an authorized job once, and pause or resume a supported schedule.
Research and external delivery retain separate permissions and outcomes.

## Rationale

Changing when work runs should be an explicit, reversible operator action with
a visible result. Active schedules do not imply authority to publish.

## Affected Product Areas

Operator management, bounded jobs, routine occurrence history and publication
approval.

## Open Questions

Can the first release adopt existing systemd job schedules or should it first
display their ownership and manage a separate supported routine? What approved
publication windows and missed-run rules should each migrating job keep?

## Product Acceptance

A new recurring trigger starts disabled. Preview runs no mission. A manual run
does not consume a scheduled occurrence. Pause prevents new scheduled work,
restart or handover cannot duplicate an occurrence, and automatic research
does not grant Dolphin automatic publishing.

## Out of Scope

General cron or shell execution, arbitrary webhooks, auto-enabled jobs,
automatic approval of external publication and implicit migration of systemd
ownership.
