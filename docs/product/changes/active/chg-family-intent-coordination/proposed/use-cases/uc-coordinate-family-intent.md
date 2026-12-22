---
id: UC-COORDINATE-FAMILY-INTENT
type: use-case
title: Understand and coordinate a family chat request
status: draft
primary-actor: ACT-FAMILY-CHAT-MEMBER
supporting-actors:
  - ACT-SPECIALIZED-AGENT
governed-by:
  - BR-EXACT-GRANTS
  - BR-BOUNDED-EXECUTION
  - BR-COMMUNICATION-AUTHORITY
---

## Goal

Read authorized information, ask a focused clarification or complete a permitted action in context.

## Trigger

A member addresses the family assistant using ordinary language.

## Preconditions

The receiver resolves a current linked actor and verified audience. Each proposed capability remains subject to current authority and confirmation rules.

## Main Flow

1. Herd proposes one bounded interpretation of the admitted turn.
2. DomusMind resolves the date, resources and actor under current household rules, and applies any required confirmation.
3. DomusMind reads or executes through the owning capability and returns its verified result in the chat.

## Alternative Flows

Clarify an ambiguous hour, subject, place or action in the same chat. Keep existing directly authorized reads available when interpretation is unavailable.

## Failure Conditions

Stale authority, repeated delivery, unavailable evidence and ambiguous targets cannot cause duplicate effects or disclosure.

## Postconditions

The member sees the actual result, link or reason. Operational audit retains correlation and outcome metadata.
