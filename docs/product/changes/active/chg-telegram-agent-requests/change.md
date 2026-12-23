---
id: CHG-TELEGRAM-AGENT-REQUESTS
type: product-change
title: Request bounded Herd work through Telegram
status: draft
base-revision: 2d2868d383b692dfa4b99de2aa45ffb48a0047a8
operations:
  add:
  - ACT-CHANNEL-PARTICIPANT
  - UC-REQUEST-CHANNEL-WORK
  - FR-TELEGRAM-AGENT-REQUESTS
  modify: []
  remove: []
---

## Problem

Herd can publish mission results, but a person in a Telegram group cannot request
the same work through Herd. The existing family receiver in DomusMind already supports admitted shared reads and interactive household writes.

## Intended Product Outcome

A linked person explicitly addresses Herd in an enrolled Telegram group. Herd
accepts one bounded request, routes it to the configured operation or a permitted
specialist, and replies in the original group if the intended result may be
shared there. An independently authorized request to publish may instead use
the configured destination for that mission. Household operations retain their
own authorization and interactive confirmation.

## Rationale

The same controlled entry point serves household requests and operator missions.
Ordinary group conversation stays out of agent context.

## Affected Product Areas

Channel participants, agent work admission, household connectors, mission
publication and delivery receipts.

## Open Questions

Which bot and groups enter the pilot? If the existing family bot is reused,
DomusMind must approve the receiver handover and the external family application
must qualify the household contract. Which public sources can substantiate
scheduled appearances for the configured speaker?

## Product Acceptance

Verify silence for ordinary conversation, one bounded request for an eligible
mention, source-specific denial, one accepted delivery or an explicit uncertain
outcome, and independent behavior for the birthday plan, public talk summary
and read-only home status scenarios.

## Out of Scope

Audio ingestion, household approval in chat, direct control of home devices,
private history import and migration of any existing publishing schedule.


## Tracking

<https://github.com/juangcarmona/herd/issues/83>
