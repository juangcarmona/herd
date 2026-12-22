---
id: FR-DOCUMENT-EVIDENCE-ANSWER
type: functional-requirement
title: Answer from current authorized document evidence
status: draft
derived-from:
  - UC-ASK-AUTHORIZED-DOCUMENT
  - CON-DOCUMENT-ANSWER-BOUNDARY
verification:
  - scenario: A question about a specific civil day returns dishes from that day with the matching PDF page and excludes the adjacent day.
  - scenario: A wedding invitation supplies the date, time and place with page references. A missing time is identified as insufficient information.
  - scenario: A scan without extractable text explains that OCR is needed. The authorized original is still available.
  - scenario: Access or a supplied revision changes before delivery. The earlier answer and citations are withheld.
  - scenario: The local specialist is unavailable. Direct authorized document search, Agenda and lists remain available independently.
---

## Requirement

Herd MUST answer only from the evidence that DomusMind authorizes for the individual question and delivery audience. Report a brief grounded answer with references to admitted evidence or an explicit indication of insufficient information. An answer with supported and unsupported parts MUST identify the missing information. DomusMind builds user-facing citations and authorizes delivery using current permissions and revisions.

## Rationale

A reader must be able to check each fact against the original and distinguish a missing fact from a complete answer. The act of asking a question does not change access to the document.
