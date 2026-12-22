---
id: UC-MANAGE-WORK-TRIGGER
type: use-case
title: Manage a trigger for authorized work
status: draft
primary-actor: ACT-HUMAN-OPERATOR
governed-by:
  - BR-EXACT-GRANTS
  - BR-BOUNDED-EXECUTION
---

## Goal

Control when a supported job runs and see what each occurrence did.

## Trigger

The operator registers or edits a trigger for a supported job.

## Preconditions

The job is known, its required source permissions are configured, and the
operator can manage its trigger.

## Main Flow

1. Select the job and inspect the trigger owner, schedule and delivery policy.
2. Preview the next occurrence in the selected timezone.
3. Save the recurring trigger disabled, or confirm enablement explicitly.
4. Herd admits each eligible occurrence once and records the result.
5. Inspect the result, run once under the same authority, or pause and resume.

## Alternative Flows

A manual run creates its own occurrence. A schedule for research can return a
draft whose publication requires separate approval.

## Failure Conditions

Missing source authority, overlap, stale events and unavailable sources produce
explicit outcomes. An uncertain delivery requires reconciliation before a retry.

## Postconditions

The operator can identify the next eligible run, the current schedule owner and
the most recent execution and delivery outcomes.
