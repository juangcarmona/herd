---
id: FR-DOCUMENT-EVIDENCE-ANSWER
type: functional-requirement
title: Answer from current authorized document evidence
status: draft
derived-from:
  - UC-ASK-AUTHORIZED-DOCUMENT
  - CON-DOCUMENT-ANSWER-BOUNDARY
verification:
  - scenario: A signed-in member can ask across the authorized library without selecting a PDF, following a clear explanation of the local processing. A private entry outside that scope contributes no evidence.
  - scenario: A question about a specific civil day returns dishes from that day with the matching PDF page and excludes the adjacent day.
  - scenario: A wedding invitation supplies the date, time and place with page references. A missing time is identified as insufficient information.
  - scenario: A scan without extractable text explains that OCR is needed. The authorized original is still available.
  - scenario: Access or a supplied revision changes before delivery. The earlier answer and citations are withheld.
  - scenario: The local specialist is unavailable. Direct authorized document search, Agenda and lists remain available independently.
  - scenario: A separately enrolled document worker requests a synopsis for one immutable file. An answer-only grant cannot authorize the purpose. The reply is bounded generated metadata, never a quotation.
  - scenario: Unreadable pages return an absent description. Revocation during inference withholds the result, and no document content is retained in runtime history or telemetry.

---

## Requirement

Herd MUST answer only from the evidence that DomusMind authorizes for the individual question and delivery audience. Report a brief grounded answer with references to admitted evidence or an explicit indication of insufficient information. An answer with supported and unsupported parts MUST identify the missing information. DomusMind builds user-facing citations and authorizes delivery using current permissions and revisions. Personal consent is limited to the attempt. Ongoing group disclosure requires separately recorded group consent for its audience.

## Rationale

A reader must be able to check each fact against the original and distinguish a missing fact from a complete answer. The act of asking a question does not change access to the document.

## Local document synopsis increment

The separately enabled machine operation accepts bounded native text or complete rendered PNG pages from the document owner. Match a dedicated synopsis purpose and exact household before local inference. Return at most 240 characters with admitted document/file identity, request, model, profile and execution correlation; unreadable content returns no description. Use the existing shared inference admission and configured budgets without tools, external fetches, cloud fallback or durable content. DomusMind owns final file/permission validation, storage, human editing and delivery. A synopsis cannot satisfy the evidence quotation contract of document answers.
