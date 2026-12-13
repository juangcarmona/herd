---
id: UC-FIND-CONFERENCE-CFPS
type: use-case
title: Find relevant public conference calls for speakers
status: draft
primary-actor: ACT-HUMAN-OPERATOR
supporting-actors:
- ACT-SPECIALIZED-AGENT
governed-by:
- BR-EXACT-GRANTS
- BR-EVIDENCE-PROVENANCE
---

## Goal

Receive relevant conference opportunities without manually repeating discovery.

## Trigger

The operator's configured daily research schedule or a supervised research run.

## Preconditions

A reviewable speaker profile, permitted public sources, an independently scoped
Cricket identity and a paired private notification destination are available.

## Main Flow

1. Discover public calls for speakers within a finite research budget.
2. Verify primary CFP evidence and compare topics with the speaker profile.
3. Retain the opportunity and a suggested talk angle with source and deadline.
4. Deliver a new recommendation during the configured notification window.

## Alternative Flows

No supported match produces no opportunity notice. Dismissed opportunities stay
dismissed. A changed deadline can qualify as a materially updated opportunity.

## Failure Conditions

Source failure, unavailable inference or invalid analysis is recorded as failure,
not as evidence of no opportunities. Failed notification remains eligible for retry.

## Postconditions

The operator can inspect retained opportunities. No application has been submitted.
