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

A signed-in household member opens a permitted PDF in Documents and asks a question about it. DomusMind keeps the answer with the current document view and links each reported fact to the applicable page. Shepherd reads evidence admitted for that question through an authorized local profile. If the evidence supports only part of the answer, the member sees which details are missing. If the PDF has no extractable text, the member sees that OCR is needed and can still open the permitted original.

Start with one selected text PDF and a single question at a time. A school-menu question resolves a specific household-local date and names only meals supported for that day. A wedding question returns the supported date, time and location. The member can ask another question from the same document. Each request uses current permissions and evidence.

## Rationale

DomusMind already owns documents, access and citations. Keeping questions in Documents puts the answer where the member can inspect the PDF and ask a follow-up. Herd contributes a bounded interpretation of authorized passages through the existing specialist admission. Search and opening the original remain useful on their own when the local model is unavailable.

## Affected Product Areas

Document answers, evidence provenance, household authorization and local inference. DomusMind owns the navigation transition for Inbox and Chats and preserves human review of consequential proposals in the owning workflow. A family-group path would require its own product acceptance and disclosure. Agenda, lists, and the scheduled family send keep their present paths.

## Open Questions

- Should the first pilot cover a member's own PDF and explicitly shared PDFs they can read, or start with their own PDF? Who authorizes local document inference, and how is that consent disclosed and withdrawn?
- What wording and citation granularity make the answer useful when dates are ambiguous, portions are unreadable, or pages conflict?
- Which note and proposal workflows in Inbox and assistant interactions in Chats need a contextual replacement before DomusMind removes those entry points? When should a group feature or multi-document questions warrant a separate increment?

## Product Acceptance

Use synthetic school timetable, menu and wedding PDFs with known page mappings. For the absent gift bank account, ranked passages alone do not satisfy the question. Require an explicit insufficient-information result. Confirm the date, dishes and wedding fields in the rendered answer and open each authorized citation. Exercise unavailable inference, a scanned PDF, ambiguous or missing fields, a conflicting passage and misleading instructions embedded in the PDF. Withdraw permission or replace a supplied revision between retrieval and delivery and verify that the answer is withheld. Check that the ordinary Documents and direct family journeys still work. Use the [runtime qualification plan](../../../../architecture/06-runtime-view/document-evidence-answers.md#qualification-plan) for revision-specific results.

## Out of Scope

OCR implementation, external-source crawling, search across households, automatic Agenda events, tools, durable model conversation history and replacing the Telegram receiver. An Agenda event proposal requires a later feature with separate review and explicit approval to commit the change.
