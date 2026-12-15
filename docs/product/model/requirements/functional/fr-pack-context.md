---
id: FR-PACK-CONTEXT
type: functional-requirement
title: Persistent inspectable conversation context
status: active
derived-from:
- UC-PACK-CONVERSATION
verification:
- scenario: "A follow-up after reload and restart uses the selected thread; a reset excludes previous messages from model context."
---

## Requirement

The product MUST retain ordered public exchanges and participant identities durably, build bounded thread context for follow-ups, and offer an explicit context reset while preserving the original answers.

## Rationale

The operator needs a continuing, understandable interaction with the pack while exact authority remains independently enforced.
