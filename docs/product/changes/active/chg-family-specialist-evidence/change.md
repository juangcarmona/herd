---
id: CHG-FAMILY-SPECIALIST-EVIDENCE
type: product-change
title: Ask Shepherd about evidence authorized for a family chat
status: draft
base-revision: 44a9cdccf2726ace0ff37a26ab63a0e391f5e5f1
operations:
  add:
    - ACT-LINKED-HOUSEHOLD-MEMBER
    - UC-REQUEST-FAMILY-SPECIALIST
    - FR-FAMILY-SPECIALIST-EVIDENCE
  modify: []
  remove: []
---

## Problem

A linked member can ask DomusMind for the shared Agenda or shopping list.
Some questions need a specialist to select relevant evidence, for example
which appointments involve travel. The existing family receiver owns the chat
and its permissions.

## Intended Product Outcome

A member can explicitly ask Shepherd about the Agenda or a shared list.
DomusMind supplies a current authorized projection for the verified audience.
Herd returns a bounded selection attributed to Shepherd and to its DomusMind
source. The scheduled summary and ordinary Agenda and list reads use the
direct DomusMind path independently of Shepherd availability.

## Rationale

DomusMind already owns the family receive path, consent and source permissions.
A separate opt-in specialist capability can use authorized evidence under
Herd's existing bounded local inference admission.

## Affected Product Areas

Specialist request admission, evidence attribution and family channel disclosure.

## Open Questions

Approve the specialist contract and first permitted inference profile before
connected use. Qualify actual pairing, disclosure and receipt through DomusMind.

## Product Acceptance

Verify the correct household and destination, explicit specialist invocation,
local selection and current disclosure before publication. Exercise revoked
scope, repeated requests, unavailable providers and empty or partial evidence.
Inspect durable receipts and telemetry for absence of questions, evidence and
answers. Verify direct Agenda and lists with Herd offline.

## Out of Scope

New receivers and schedulers, writes, general tool access, documents, and
authority to disclose another household's evidence.


## Tracking

<https://github.com/juangcarmona/herd/issues/79>
