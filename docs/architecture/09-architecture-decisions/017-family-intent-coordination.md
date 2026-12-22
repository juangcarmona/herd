# ADR 017 — Coordinate typed family chat intents

Status: proposed.

## Context

The current DomusMind Telegram receiver owns identity, consent, replay and delivery. A natural menu question may instead get Agenda help. Routine action requests can lead to Inbox even when its interpreter is unavailable. The owner wants family reads, actions and clarification in the same chat and wants to keep the web Agenda views.

## Decision proposed

Retain the sole DomusMind receiver while Herd interprets admitted turns using the bounded local broker. DomusMind invokes its existing read handlers or commands under current authority. Put typed proposals and clarification at the [family intent boundary](../06-runtime-view/family-intent-coordination.md). Keep [family evidence selection](015-family-specialist-evidence.md) and [document answers](016-document-evidence-answers.md) independent. The [Product Change](../../product/changes/active/chg-family-intent-coordination/change.md) remains draft.

The model may propose an operation and typed arguments within an admitted catalog. The caller supplies the trusted actor, household and audience outside that proposal. Exact source/tool permissions remain independent of species or presentation. Owl is a candidate coordinator. Shepherd's household role and existing grants remain in place.

For the first service adapter, propose an explicit `documentAnswers.enableIntentPlanning` opt-in on the existing dedicated mTLS listener. Its default is disabled. Opting in would admit `POST /family/v1/plan-intent` for an existing exact `document-answer` machine grant bound to the same Telegram-group audience. This extends that machine admission to a bounded planning purpose and needs operator approval. It creates no household write, consent or tool grant. Use a separate replay namespace and the same Shepherd workload budget. DomusMind continues to decide which operations are allowed for the current actor.

## Alternatives and consequences

Extending Telegram keywords preserves a simple local fallback, but misses ordinary language and mixes routing with domain rules. Moving reception to Herd now would require a separate cursor, lease, binding and publication migration before useful actions. Retaining the receiver allows the authority handoff to be verified first. A future transition must preserve one polling owner, pending delivery, cursor and rollback evidence.

Keep family content out of the trusted-operator Pack transcript and telemetry. A later family conversation store needs its own participant scope and retention. DomusMind keeps current note, proposal, chat and audit records accessible while contextual replacements are qualified. Neither navigation retirement nor broader confirmation policy follows from this ADR.
