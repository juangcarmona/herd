---
id: FR-RESPONSE-BREVITY
type: functional-requirement
title: Prefer concise responses without default token cutoffs
status: draft
derived-from:
- UC-CONSULT-AGENT
verification:
- scenario: A complete response exceeds the preferred summary or detail length and remains readable in retained history.
- scenario: Local inference omits generation token caps while deadlines, iteration limits and tool authorization remain enforced.
---

## Requirement

Agents SHOULD lead with a concise conclusion and include supporting detail only when useful. Preferred response lengths MUST NOT reject an otherwise valid complete response. Herd MUST NOT impose generation or aggregate token ceilings by default on local inference. Explicit operator token ceilings remain supported for compatibility. Usage MUST remain measured when supplied and unknown when absent.

## Rationale

A complete useful answer matters more than a stylistic length target. Local inference does not incur provider token charges.

## Boundaries

Kernel identity, exact authorization, shared inference admission, deadlines, iteration and tool limits, input validation and finite transport/storage envelopes remain enforced. Provider-truncated or malformed output MUST NOT be presented as complete. This change does not configure or restart the model server.
