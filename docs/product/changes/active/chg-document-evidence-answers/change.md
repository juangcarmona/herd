---
id: CHG-DOCUMENT-EVIDENCE-ANSWERS
type: product-change
title: Ask about authorized household documents
status: draft
base-revision: 44a9cdccf2726ace0ff37a26ab63a0e391f5e5f1
operations:
  add:
    - ACT-HOUSEHOLD-DOCUMENT-READER
    - UC-ASK-AUTHORIZED-DOCUMENT
    - FR-DOCUMENT-EVIDENCE-ANSWER
    - CON-DOCUMENT-ANSWER-BOUNDARY
  modify: []
  remove: []
---

## Problem

A member can upload a PDF and retrieve cited passages in the DomusMind candidate. To learn what the school serves on a given day or when and where a wedding takes place, the member still has to read and combine those passages. Juan wants to ask those questions from his documents and has asked DomusMind to remove Inbox and Chats from the household experience while preserving human review in context.

## Intended Product Outcome

A signed-in household member asks a question in Documents about the household library they are allowed to read. They may optionally narrow the question to one PDF. A clear explanation identifies which sources can be consulted and that an approved local model processes the admitted excerpts. When current access and policy allow it, voluntarily submitting the question authorizes that bounded personal attempt. There is no provider setup, second permission prompt, or per-PDF grant step in that flow. DomusMind links each reported fact to the applicable page. If the evidence supports only part of the answer, the member sees which details are missing. If an opened PDF has no extractable text, the member sees that OCR is needed and can still open the permitted original.

The first experiment uses one selected text PDF and a single question at a time to establish evidence support and citation validation. The intended library journey does not require file selection. A school-menu question resolves a specific household-local date and names only meals supported for that day. A wedding question returns the supported date, time and location. The member can ask another question from the same document. Each request uses current permissions and evidence.

## Rationale

DomusMind already owns documents, access and citations. Keeping questions in Documents puts the answer where the member can inspect the PDF and ask a follow-up. Herd contributes a bounded interpretation of authorized passages through the existing specialist admission. Search and opening the original remain useful on their own when the local model is unavailable.

## Affected Product Areas

Document answers, evidence provenance, household authorization and local inference. DomusMind owns the navigation transition for Inbox and Chats and preserves human review of consequential proposals in the owning workflow. A future family-group path requires a separate durable group consent, for documents actually authorized for that group, with current audience and revision checks at each answer. A group question may use its eligible shared library without the sender selecting a PDF. The personal attempt conveys no group publishing authority. Agenda, lists, and the scheduled family send keep their present paths.

## Open Questions

- Agree the explanation shown before personal questions, the authorized library search scope, and how operator policy admits and disables the local profile. Existing narrower grants remain narrow.
- What wording and citation granularity make the answer useful when dates are ambiguous, portions are unreadable, or pages conflict?
- Which note and proposal workflows in Inbox and assistant interactions in Chats need a contextual replacement before DomusMind removes those entry points? When should a separately consented group feature warrant its own increment?

## Product Acceptance

Use synthetic school timetable, menu and wedding PDFs with known page mappings. For the absent gift bank account, ranked passages alone do not satisfy the question. Require an explicit insufficient-information result. Confirm the date, dishes and wedding fields in the rendered answer and open each authorized citation. Exercise unavailable inference, a scanned PDF, ambiguous or missing fields, a conflicting passage and misleading instructions embedded in the PDF. Withdraw permission or replace a supplied revision between retrieval and delivery and verify that the answer is withheld. Check that the ordinary Documents and direct family journeys still work. Use the [runtime qualification plan](../../../../architecture/06-runtime-view/document-evidence-answers.md#qualification-plan) for revision-specific results.

## Out of Scope

OCR for indexed source evidence, external-source crawling, search across households, automatic Agenda events, tools, durable model conversation history and replacing the Telegram receiver. An Agenda event proposal requires a later feature with separate review and explicit approval to commit the change.

## Owner-directed synopsis increment — 22 December 2026

The owner authorized background, editable, revision- and permission-bound document synopses in the family platform. The draft document evidence requirement now includes the separate machine synopsis operation. It processes only the pages that DomusMind admits to the approved local workload and returns generated metadata. It grants no human audience, original-file custody, indexed-evidence authority or deployment permission.


## Tracking

<https://github.com/juangcarmona/herd/issues/80>
