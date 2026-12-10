---
id: UC-COLLABORATIVE-INVESTIGATION
type: use-case
title: Investigate connectivity with Hawk and Spider
status: draft
primary-actor: ACT-HUMAN-OPERATOR
bounded-context: BC-COMMONS
governed-by:
- BR-COMMUNICATION-AUTHORITY
- BR-DELEGATION-BUDGET
- BR-DURABLE-EXCHANGE
- BR-KNOWLEDGE-CLASSIFICATION
- BR-HUMAN-CONTROL
---

## Goal

Investigate connectivity with Hawk and Spider

## Trigger

The operator explicitly requests the bounded journey.

## Preconditions

An accepted product baseline and independently authorized participants exist.

## Main Flow

1. The operator discovers Suricata, Hawk and Spider.
2. The operator opens a durable conversation with Hawk and requests a connectivity investigation.
3. Hawk discovers Spider’s relevant effective capabilities and availability.
4. Hawk sends an authenticated, authorized request to Spider.
5. Spider reads only independently authorized connectivity observations.
6. Spider reports a structured result with evidence references.
7. Hawk synthesizes facts, hypotheses and uncertainty.
8. The operator observes history and termination, including after reload.

## Alternative Flows

Unavailable real observations may be replaced by explicitly marked synthetic fixtures for evaluation.

## Failure Conditions

Denied authority, expired work, unavailable inference, child failure or exhausted budget produce explicit terminal results without uncontrolled retry.

## Postconditions

Messages, evidence references, actual usage and termination remain inspectable; no real infrastructure mutation occurs.
