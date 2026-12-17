---
id: UC-CONDITIONAL-MAINTENANCE
type: use-case
title: Maintain Bastion only when local pressure requires it
status: active
primary-actor: ACT-HUMAN-OPERATOR
supporting-actors:
- ACT-SPECIALIZED-AGENT
- ACT-INFRASTRUCTURE-OBSERVER
bounded-context: BC-EXECUTION
governed-by:
- BR-CONDITIONAL-CLEANUP
- BR-BOUNDED-EXECUTION
- BR-EVIDENCE-PROVENANCE
---

## Goal

Detect local resource pressure promptly while avoiding routine inference, and relieve only the approved temporary-file pressure with inspectable outcomes.

## Trigger

A lightweight local observation detects a new or worsening incident. Cleanup additionally requires eligible expired candidates under independent operator policy.

## Preconditions

Private operator policy and durable state are available. Suri uses its existing authenticated bounded assessment API. Telegram sending requires the existing paired private group. Cleanup cannot obtain authority through a conversation or model response.

## Main Flow

1. Sample local space, inodes, memory and load every minute without invoking a model, remote probes or the network collector.
2. Retain incident transitions, consult Suri only for a new or worsening incident under deduplication and cooldown, and preserve the existing daily summary schedule.
3. Admit a deterministic Castor operation only for current pressure with eligible expired generated temporary candidates. Revalidate each candidate and enforce policy limits before deletion.
4. Verify actual removals and fresh resource state. Persist an inspectable result that distinguishes intervention, remaining pressure, failure and recovery.
5. Send the verified result, error or meaningful recovery to the paired Telegram group. Avoid duplicate unchanged notices. The independent network collector runs every thirty minutes.

## Alternative Flows

Without eligible candidates, retain the pressure and explain that cleanup could not safely act. Without an incident, the monitor performs only local measurements. A partial bounded cleanup can leave pressure unresolved; report the remaining state explicitly.

## Failure Conditions

Invalid or unavailable policy, stale evidence, active candidates, traversal changes, storage failure, unavailable Suri or Telegram and interrupted execution retain explicit failure or uncertainty. Model failure never grants authority. A delivery receipt proves API acceptance, not that a human read the message.

## Postconditions

The operator can inspect measured pressure, bounded attempts, verified effects and notification status. No shell, generic administrative capability or credential is given to an animal. Castor receives only two independently granted typed maintenance operations. Household read-only routines and inference infrastructure remain unchanged.
