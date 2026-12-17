---
id: FR-CHAT-BASTION-MAINTENANCE
type: functional-requirement
title: Confirm and inspect fixed Castor cleanup in the operator conversation
status: active
derived-from:
- UC-REQUEST-BASTION-MAINTENANCE
- BR-CONDITIONAL-CLEANUP
verification:
- scenario: Asking for cleanup proposes a fixed card; only explicit operator confirmation queues one Castor execution.
- scenario: Model text, unconfirmed proposals, stale confirmations, routines and missing independent grants cannot execute cleanup.
- scenario: Deterministic execution retains actual gateway results without a model call; duplicates and restarts do not repeat uncertain effects.
---

## Requirement

The product MUST expose the existing bounded Bastion maintenance through a fixed proposal, explicit operator confirmation and deterministic Castor execution with an inspectable conversation result. Models MUST NOT confirm, select paths or fabricate execution receipts. Other nodes, broader cleanup and household routines retain their existing restrictions.

## Rationale

An available maintenance agent must be reachable from the operator's task without granting a general shell or equating conversation with deletion authority.
