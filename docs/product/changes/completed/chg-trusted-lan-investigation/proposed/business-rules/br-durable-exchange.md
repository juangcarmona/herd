---
id: BR-DURABLE-EXCHANGE
type: business-rule
title: Durable bounded communication
status: draft
---

## Rule

The product MUST durably retain accepted public messages, ordered revisions, processing status and bounded terminal evidence. Idempotency MUST bind authenticated identity, conversation and content. Same-key/same-content repeats return the retained state without executing again; changed content is rejected. Overdue work expires. Interruption after a possible effect MUST become explicitly uncertain until reconciled, without blind retry or an exactly-once claim. Storage or capacity failure MUST reject new acceptance before admitting work; it cannot report success and discard history.

## Rationale

Keep a collaborative society governable under failure and untrusted input.

## Examples

Repeating the same accepted input returns the same task and history; changed content under that key is rejected.

## Exceptions

None.
