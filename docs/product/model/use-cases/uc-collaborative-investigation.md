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
- BR-EVIDENCE-PROVENANCE
- BR-HUMAN-CONTROL
- BR-KERNEL-IDENTITY
- BR-EXACT-GRANTS
- BR-INFERENCE-ADMISSION
uses-terms:
- TERM-CONVERSATION
- TERM-MESSAGE
---

## Goal

Investigate connectivity with Hawk and Spider

## Trigger

The operator explicitly requests the bounded journey.

## Preconditions

The owner-approved baseline is integrated before implementation. The trusted-LAN operator starts an explicitly bounded read-only investigation. Communication policy and each recipient infrastructure grant are independent. Synthetic fixtures are visibly labeled; no live grants are expanded.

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

Accepted public messages, typed evidence references, observed usage or explicitly unknown usage, and termination remain inspectable after browser reload or service restart. Durable history is product data, not raw telemetry or model reasoning. No real infrastructure mutation occurs.
