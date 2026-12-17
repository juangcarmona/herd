---
id: CHG-CHAT-BASTION-MAINTENANCE
type: product-change
title: 'Confirm bounded Castor maintenance from the operator conversation'
status: applied
base-revision: '9c263f52e43458a744e8f8f38f206a7bcfaa02aa'
operations:
  add:
  - UC-REQUEST-BASTION-MAINTENANCE
  - FR-CHAT-BASTION-MAINTENANCE
  modify: []
  remove: []
---

## Problem

An operator asked Owl to involve Castor in Bastion cleanup. Owl's consultation directory omitted Castor and the conversation offered no way to invoke the already approved maintenance operation.

## Intended Product Outcome

The operator can ask for Bastion cleanup, inspect a fixed Castor confirmation card, explicitly confirm once and receive a receipt-derived result in that conversation. A model can propose the card but cannot confirm it or choose deletion targets. Existing independent maintenance grants and temporary-file policy remain necessary.

## Rationale

On 2026-12-17 the owner rejected the disconnected experience, asked where Castor was, and instructed "Arreglalo" after the gap and the intended operator-to-Owl-to-Castor flow were explained. This authorizes implementing, applying and deploying that specific integration with existing bounded Bastion maintenance. The confirmation card is the per-operation human control; this change does not approve more roots, remote actions or generic shell access.

## Affected Product Areas

Shared operator conversations and bounded execution. Read-only node observation and household routines retain their scope.

## Open Questions

None for the existing fixed Bastion operation. Other nodes and cleanup categories require separate decisions.

## Product Acceptance

Asking Owl to clean Bastion produces an explicit scoped confirmation card without deletion. Confirming once runs deterministic Castor under its own identity and returns actual effects, no candidates, denial or uncertainty. Duplicate confirmations do not queue another execution. Restart cannot replay an uncertain effect. Castor is independently consultable for advice.

## Out of Scope

Generic shell, model-selected paths, additional cleanup roots, Docker pruning, repository/worktree deletion, remote actuation, inference changes and modification of read-only routines. Automatic Telegram sends are not added to manual chat execution.
