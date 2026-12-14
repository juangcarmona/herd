---
id: FR-REQUEST-TRACKING
type: functional-requirement
title: Follow requests through consistent task cards and shared history
status: draft
derived-from:
- UC-CONSULT-AGENT
- UC-COLLABORATIVE-INVESTIGATION
verification:
- id: RETAINED-REQUEST
  scenario: Reload and service restart retain the same public request and result without replaying work.
- id: IDENTITY-BOUND
  scenario: A peer cannot write or read another agent's individual history; the operator index remains inaccessible over the agent socket.
- id: TRUTHFUL-RESULT
  scenario: Partial, failed, uncertain and returned-response states remain distinct, with unknown usage and safe rich text.
- id: CAPACITY
  scenario: Full or unavailable durable storage rejects a new individual history record before inference.
---

## Requirement

The operator can follow each request through recorded activity, a public result,
optional formatted detail, evidence and observed usage. Individual and
collaborative requests appear in the same operator history, with truthful storage
and coverage information. The trusted-LAN workspace shares public questions and
responses between operators; it provides no per-user confidentiality. Inference
telemetry and audit remain free of questions, answers and private model reasoning.

Standalone request history is private durable product state, bounded to 1,000
requests, 4,096 question characters and 65,536 answer characters per request.
Capacity or storage failure rejects history admission before model work. Accepted
history is never silently evicted. Interruption is marked uncertain without replay.
Only the authenticated owner of an execution may publish its public question and
result. Agents cannot read other principals' history or the operator index.

Cards distinguish a returned response from verified task success, partial evidence,
failure, cancellation and uncertain termination. Progress derives from recorded
events rather than fabricated percentages. A short conclusion may precede tables,
lists or other bounded text detail. Formatting cannot create observations, turn
unknown usage into zero, or execute model-supplied HTML or scripts.

## Rationale

Operators need to recover requests and understand results without reading a technical transcript or treating execution completion as proven task success.
