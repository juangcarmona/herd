---
id: FR-PACK-QUESTION
type: functional-requirement
title: Resumable operator questions
status: active
derived-from:
- UC-PACK-QUESTION
verification:
- scenario: "A room ambiguity shows a choice, survives reload and resumes once after an answer; duplicate answers do not duplicate work."
---

## Requirement

The product MUST record structured clarification choices and waiting state, accept each answer idempotently and continue the intended conversation without reserving inference while waiting.

## Rationale

The operator needs a continuing, understandable interaction with the pack while exact authority remains independently enforced.
