---
id: CHG-FAMILY-INTENT-COORDINATION
type: product-change
title: 'Interpret and coordinate family chat requests'
status: draft
base-revision: '9b0b51ca3faa56b0dda807cd04665c556c62df0e'
operations:
  add:
    - ACT-FAMILY-CHAT-MEMBER
    - UC-COORDINATE-FAMILY-INTENT
    - FR-FAMILY-INTENT-COORDINATION
  modify: []
  remove: []
---

## Problem

Natural family requests can fall through to generic help or an Inbox interpreter that is unavailable. The same words can refer to an Agenda read, an action or a question about a document.

## Intended Product Outcome

A linked member asks a question or gives an instruction in the family chat. Herd interprets it, and DomusMind gives an authorized result or clarifies there. A completed change has a real resource link. The web Agenda keeps its day, member, week and month views.

## Rationale

The family already uses one Telegram chat for human conversation and daily household information. It should be possible to finish ordinary actions there without a second assistant surface.

## Affected Product Areas

Intent and clarification, command confirmation, specialist consultation, document readiness and source attribution. `CHG-FAMILY-SPECIALIST-EVIDENCE` and `CHG-DOCUMENT-EVIDENCE-ANSWERS` remain separate drafts. Reconcile linked-member terminology before applying either overlap. `FR-OWL-CONSULTATION` and `FR-SHEPHERD-HOME-ASSISTANT-SKILL` remain effective.

## Open Questions

- Consider one household-write policy for the verified group. Retain per-operation domain enforcement without asking members to set up each tool or resource. Decide which clear reversible requests can run immediately and which require explicit confirmation. Existing Inbox and Telegram confirmation rules continue to apply.
- Decide treatment of actual overlaps and point events. Establish contextual access to existing notes, approvals, and assistant history before retiring Inbox or Chats navigation.
- Decide whether Owl should coordinate family requests in addition to the existing Pack role. A manifest and independent grants are still required for specialist access. Physical receiver migration is a separate proposal.

## Product Acceptance

- Ask for today's Agenda by member and see authorized entries and empty members. Distinguish an overlap from an all-day reminder and leave unspecified durations unresolved.
- Clarify 08:00 versus 20:00 in Telegram. An explicit self request ultimately returns one committed event and its link, even when the update repeats.
- Create a named shopping list from a misspelled request. Show active empty lists in the catalog and distinguish items, no lists and denied access. Resolve houses as property Assets.
- Read temperature only from a currently authorized Home Assistant sensor for the correct site and room. Missing or ambiguous readings stay unresolved.
- A menu answer cites admitted page evidence for the resolved day. A pending, failed or partial index does not establish a missing fact or actual consumption.

## Out of Scope

Receiver migration, OCR delivery, changes to web Agenda layout, deletion of existing records and automatic grant expansion.

## Proposed Owl topic slice

The owner directed Owl to coordinate Agenda and Shopping with Rooster and Squirrel. Remember confirmed named Shopping topics per actor so a member can alternate Navidad and Compra semanal, including after an Agenda read. Announce a topic switch only after checking the remembered list. Preserve native confirmation and current disclosure. Accept an explicit destination over context and ask when multiple current authorized topics fit. A canceled or failed command cannot establish a topic, and a delayed acknowledgement cannot displace a later confirmed focus. The draft does not grant tool permissions or activate a runtime.


## Tracking

<https://github.com/juangcarmona/herd/issues/79>
