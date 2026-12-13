---
id: UC-READ-AI-MICRO-NEWSLETTER
type: use-case
title: Receive a concise source-linked AI research edition
status: draft
primary-actor: ACT-HUMAN-OPERATOR
supporting-actors:
- ACT-SPECIALIZED-AGENT
governed-by:
- BR-KERNEL-IDENTITY
- BR-EXACT-GRANTS
- BR-BOUNDED-EXECUTION
- BR-EVIDENCE-PROVENANCE
- BR-HUMAN-CONTROL
---

## Goal

Stay current with relevant AI developments through a small, reviewable Spanish edition.

## Trigger

A supervised research request. The intended later cadence is every two days;
unattended activation waits for editorial review and a confirmed publication hour.

## Preconditions

Permitted public sources, an independently scoped Dolphin identity and the
operator-selected Telegram channel using the existing bot are configured privately.

## Main Flow

1. Collect a finite recent set of public papers, news and technical articles.
2. Evaluate relevance to agents, multiagent systems, AI-assisted SDLC, software
   factories and local models, while allowing major relevant AI developments.
3. Save up to three source-linked titles with one or two Spanish sentences each.
4. Let the operator inspect and explicitly publish a selected saved edition.
5. Retain the delivery outcome and published sources to suppress repetition.

## Alternative Flows

Fewer than three useful items produce a shorter edition. No supported item produces
no fabricated newsletter. A failed delivery is distinct from an accepted send.

## Failure Conditions

Missing grants, unavailable or stale sources, invalid model selections and delivery
errors produce explicit bounded outcomes. They do not become successful empty research.

## Postconditions

The edition and delivery metadata remain privately reviewable. The agent cannot
read credentials, select arbitrary sources or destinations, or activate a timer.
