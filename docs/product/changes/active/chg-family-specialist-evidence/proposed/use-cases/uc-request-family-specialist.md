---
id: UC-REQUEST-FAMILY-SPECIALIST
type: use-case
title: Ask Shepherd about shared evidence
status: draft
primary-actor: ACT-LINKED-HOUSEHOLD-MEMBER
supporting-actors:
  - ACT-SPECIALIZED-AGENT
governed-by:
  - BR-EXACT-GRANTS
  - BR-BOUNDED-EXECUTION
  - BR-COMMUNICATION-AUTHORITY
---

## Goal

Identify the entries relevant to a question within the authorized projection.

## Trigger

A linked member explicitly addresses Shepherd in the verified DomusMind channel.

## Preconditions

DomusMind has current consent for the audience, operation and local inference.
Herd has an independent grant for the service and exact household and audience.

## Main Flow

1. DomusMind admits the channel request and prepares an authorized Agenda or
   list projection.
2. Herd authenticates the service and runs a bounded Shepherd evidence selection.
3. DomusMind verifies the response and live disclosure authority, then replies
   with the effective producer and source.

## Alternative Flows

Ordinary Agenda and list questions use the direct DomusMind path. DomusMind can
also offer its authorized direct view when specialist work is unavailable.

## Failure Conditions

Stale authority, mismatched audience, replay and provider failure suppress
specialist results. Partial evidence retains its qualification.

## Postconditions

The response identifies the producer and source. Durable traces contain
execution metadata only.
