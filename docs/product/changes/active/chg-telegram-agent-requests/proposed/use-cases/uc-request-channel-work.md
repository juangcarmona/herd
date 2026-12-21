---
id: UC-REQUEST-CHANNEL-WORK
type: use-case
title: Ask Shepherd for Agenda in a private chat
status: draft
primary-actor: ACT-CHANNEL-PARTICIPANT
supporting-actors:
  - ACT-SPECIALIZED-AGENT
governed-by:
  - BR-EXACT-GRANTS
  - BR-BOUNDED-EXECUTION
  - BR-COMMUNICATION-AUTHORITY
---

## Goal

Receive one private Shepherd reply for an authorized Agenda question.

## Trigger

An invited adult explicitly invokes the enrolled test bot in an original
private text message.

## Preconditions

DomusMind has proved the adult's link to the sender and destination and
independently granted the narrow Agenda read. Herd has admitted the exact
Shepherd operation and the approved local inference profile.

## Main Flow

1. Herd claims the update once and checks the private transport context.
2. DomusMind validates the current link and read scope. Shepherd interprets
   the bounded request through the approved local profile.
3. DomusMind reads one allowed Agenda window and returns a minimal projection.
4. Herd obtains a fresh decision for the same projection and destination
   immediately before sending the attributed private reply.
5. Herd records a redacted outcome.

## Alternative Flows

If the approved local model is unavailable, the bot can report a fixed
unavailable status after checking that the private link is still current.
A successful empty Agenda read receives an attributed empty result.

## Failure Conditions

Ordinary, forwarded or out-of-scope messages start no work. Revoked or
unverifiable authority prevents family disclosure. Empty, denied, unavailable
and uncertain outcomes stay distinct. An uncertain send awaits reconciliation.

## Postconditions

Cursor, deduplication and outcome metadata support recovery. Pack history,
logs and telemetry contain no family content.
