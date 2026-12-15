---
id: FR-ROUTINE-OUTCOME
type: functional-requirement
title: Explicit routine news and failure outcomes
status: active
derived-from:
- UC-READ-ROUTINE
verification:
- scenario: "A no-news occurrence does not produce a news notification; an unavailable source is not classified as unchanged or successful."
---

## Requirement

The product MUST record news, no-news, unavailable source and failure separately and notify according to the confirmed routine while making repeated failures visible.

## Rationale

The operator needs a continuing, understandable interaction with the pack while exact authority remains independently enforced.
