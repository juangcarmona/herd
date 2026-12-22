---
id: UC-ASK-AUTHORIZED-DOCUMENT
type: use-case
title: Ask about a selected household PDF
status: draft
primary-actor: ACT-HOUSEHOLD-DOCUMENT-READER
supporting-actors:
  - ACT-SPECIALIZED-AGENT
governed-by:
  - BR-EXACT-GRANTS
  - BR-EVIDENCE-PROVENANCE
---

## Goal

Get a short answer with links to the pages that support it without leaving Documents.

## Trigger

The member asks what the school serves on a given date, or asks for the date, time and place of a wedding after opening its invitation.

## Preconditions

DomusMind has authenticated the member and established current read access, the delivery audience and consent for document inference. The selected PDF has a text revision eligible for search.

## Main Flow

1. The member opens or uploads the PDF in Documents, waits for text to be ready and enters a question.
2. DomusMind retrieves eligible passages for the selected revision. For a menu question it resolves the requested date in the household's civil calendar or asks the member to clarify.
3. Shepherd derives a brief answer grounded in the supplied passages. DomusMind rechecks access, the audience and the evidence revisions before displaying it with citations.
4. The member opens a citation or asks another question from Documents.

## Alternative Flows

Show supported details and mark the remaining details as insufficient. Highlight unresolved conflicting evidence with the applicable passages. When a PDF lacks extractable text, explain that OCR is needed and keep the original accessible under its current permissions. When local inference is unavailable, the member can still use any currently authorized search passages independently.

## Failure Conditions

Expired or revoked access, an unverified destination, or evidence that is no longer authorized stops answer delivery. An answer with invalid references is withheld. An outdated answer is never used as retrieval evidence for a new question.

## Postconditions

The member can verify the answer in DomusMind. The question and answer have no effect on documents or Agenda.
