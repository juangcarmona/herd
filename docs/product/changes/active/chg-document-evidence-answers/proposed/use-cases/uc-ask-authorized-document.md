---
id: UC-ASK-AUTHORIZED-DOCUMENT
type: use-case
title: Ask about the authorized household document library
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

The member asks what the school serves on a given date, or asks for the date, time and place of a wedding from Documents. The member can narrow the question to a specific PDF.

## Preconditions

DomusMind has authenticated the member and established current read access, a personal delivery audience and local processing policy. The member sees which sources may be consulted and how the question is processed. Voluntary submission authorizes that attempt within the policy and current access.

## Main Flow

1. The member enters a question in Documents. They can ask across the authorized library or narrow the request to a document with searchable text.
2. DomusMind retrieves passages only from currently authorized revisions in scope. For a menu question it resolves the requested date in the household's civil calendar or asks the member to clarify.
3. Shepherd derives a brief answer grounded in the supplied passages. DomusMind rechecks access, the audience and the evidence revisions before displaying it with citations.
4. The member opens a citation or asks another question from Documents.

## Alternative Flows

The first synthetic experiment starts from one selected PDF to bound retrieval and verification. The wider journey supports questions without choosing a file. Show supported details and mark the remaining details as insufficient. Highlight unresolved conflicting evidence with the applicable passages. When a PDF lacks extractable text, explain that OCR is needed and keep the original accessible under its current permissions. When local inference is unavailable, the member can still use any currently authorized search passages independently.

## Failure Conditions

Expired or revoked access, an unverified destination, or evidence that is no longer authorized stops answer delivery. An answer with invalid references is withheld. An outdated answer is never used as retrieval evidence for a new question.

## Postconditions

The member can verify the answer in DomusMind. The question and answer have no effect on documents or Agenda.
