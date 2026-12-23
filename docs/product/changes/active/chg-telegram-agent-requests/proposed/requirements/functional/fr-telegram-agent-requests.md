---
id: FR-TELEGRAM-AGENT-REQUESTS
type: functional-requirement
title: Admit scoped Telegram requests and deliver authorized results
status: draft
derived-from:
  - UC-REQUEST-CHANNEL-WORK
verification:
  - id: EXPLICIT-INVOCATION
    scenario: A linked participant's mention is admitted once, while an ordinary message, revoked binding or unapproved group starts no work.
  - id: BIRTHDAY
    scenario: An authorized birthday request returns a draft link, and another authorized member can retrieve the confirmed plan after approval in the family application.
  - id: PUBLIC-TALKS
    scenario: A requested public talk summary cites confirmed sessions for the configured speaker and publishes only to the independently authorized group.
  - id: HOUSEHOLD-STATUS
    scenario: An authorized home summary reports source freshness and withholds details after the destination audience changes.
  - id: UNCERTAIN-DELIVERY
    scenario: An ambiguous publication records an uncertain delivery and a duplicate inbound message does not repeat the work.
---

## Requirement

Herd MUST accept only explicit original invocations from authorized linked
participants in enrolled Telegram groups. Admission MUST deduplicate the source
message and enforce sender, operation and destination permissions independently
of model output. Ordinary conversation MUST NOT enter agent context, invoke a
model or query sources. Household workflows MUST honor source authorization and
return only results permitted for the current audience. A request to publish
MUST use an independently configured destination that is revalidated at send time.

## Rationale

Group members need a quiet, predictable entry point for bounded work. Existing
senders and exact agent grants remain independently governed.
