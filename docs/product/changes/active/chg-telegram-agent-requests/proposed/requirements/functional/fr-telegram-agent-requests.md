---
id: FR-TELEGRAM-AGENT-REQUESTS
type: functional-requirement
title: Authorize a private Shepherd Agenda reply
status: draft
derived-from:
  - UC-REQUEST-CHANNEL-WORK
verification:
  - id: PRIVATE-SHEPHERD
    scenario: One linked adult receives one attributed reply to one explicit private Agenda request.
  - id: REVOKED-BEFORE-SEND
    scenario: Revocation after reading withholds family content and replay cannot disclose it.
  - id: REPEATED-UPDATE
    scenario: Repeated updates across restart neither re-execute nor send again.
  - id: MODEL-UNAVAILABLE
    scenario: An unavailable local model produces a safe attributed status with no Agenda read or alternate provider.
  - id: UNCERTAIN-DELIVERY
    scenario: A lost acknowledgement leaves an uncertain receipt and replay cannot resend.
  - id: TRANSIENT-FAMILY-CONTENT
    scenario: Durable state, Pack history, logs and telemetry contain no family content.
---

## Requirement

Herd MUST process eligible original text invocations for one linked adult in
one dedicated private test bot. Herd MUST deduplicate the update before any
work and enforce its exact Shepherd, operation and budget boundaries. The
request uses approved local inference and at most one read-only Agenda query.
DomusMind MUST decide the link, current member permissions and minimal read
projection, then revalidate disclosure of that result to the original private
destination immediately before transmission. Herd MUST withhold content when
authority or required dependencies are unavailable, distinguish empty and
failed reads, and record uncertain sends without retrying automatically.
Herd MUST keep family content out of Pack history, durable execution records,
logs and telemetry.

## Rationale

The adult receives a bounded response under current authority. The operator
can pause the experiment while the family's scheduled Agenda continues.
