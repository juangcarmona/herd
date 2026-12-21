---
id: CHG-TELEGRAM-AGENT-REQUESTS
type: product-change
title: Read Agenda with Shepherd in a private Telegram pilot
status: draft
base-revision: 44a9cdccf2726ace0ff37a26ab63a0e391f5e5f1
operations:
  add:
    - ACT-CHANNEL-PARTICIPANT
    - UC-REQUEST-CHANNEL-WORK
    - FR-TELEGRAM-AGENT-REQUESTS
  modify: []
  remove: []
---

## Problem

A linked adult needs a private way to ask Shepherd for a bounded Agenda read.
The family group's scheduled Agenda is a separate DomusMind journey.

## Intended Product Outcome

After qualifying the DomusMind group Agenda, an invited adult can use one
separate test bot in a private chat and receive one attributed Shepherd reply
based on one currently authorized Agenda read.

## Rationale

A separate bot allows the operator to stop the private experiment independently
of the family's scheduled Agenda.

## Affected Product Areas

Channel admission, bounded Shepherd execution, authorized Agenda reads and
private delivery outcomes.

## Open Questions

Confirm the first Agenda window and permitted fields with DomusMind. Agree
binding and grant expiry, the disclosure contract, the approved local model
and retention and recovery limits before enabling the pilot.

## Product Acceptance

Verify the exact adult, private bot and operation and one attributed reply.
Exercise unlinking or revocation before delivery, duplicate updates across
restart, unavailable inference with a safe outcome and an uncertain send with
no automatic retry. Inspect durable state and telemetry for absence of family
content. Genuine family-device acceptance follows group Agenda qualification.
Synthetic tests use only fabricated data.

## Follow-up Increments

Managed integrations and triggers retain their own Product Changes. Birthday
capture, public talks and household status retain independent acceptance in
the [runtime proposals](../../../../architecture/06-runtime-view/telegram-and-integrations.md).

## Out of Scope

Group requests, contact with other agents, writes, attachments, additional bots,
triggers and migration of any existing receiver or publisher are outside this pilot.
