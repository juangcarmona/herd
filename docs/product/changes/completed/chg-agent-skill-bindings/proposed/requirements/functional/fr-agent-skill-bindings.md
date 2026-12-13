---
id: FR-AGENT-SKILL-BINDINGS
type: functional-requirement
title: Deliver selected pinned skills with required context and bounded native loading
status: draft
derived-from:
- UC-CONFIGURE-AGENT-SKILLS
verification:
- id: REQUIRED-CONTEXT
  scenario: A selected required skill instruction body is present before every actual model request, including requests following tool calls.
- id: OPTIONAL-LOADING
  scenario: Optional metadata is advertised and native framework tools load only selected bounded skill bodies and non-executable resources.
- id: FAIL-CLOSED
  scenario: Unknown, missing, corrupt, duplicate and oversized bindings fail closed with definition diagnostics or startup failure.
- id: INDEPENDENT-GRANTS
  scenario: Agents without bindings retain previous behavior and selecting a skill neither changes exact policy grants nor exposes scripts or unselected catalog files.
---

## Requirement

The product MUST let the operator bind required and optional skills per agent from
a trusted shared snapshot of the existing pinned operational catalog. Bindings MUST
be validated for known names, integrity, uniqueness and finite size/count limits.
Only the authenticated agent's selected bundles MUST be delivered to its runtime;
no broad catalog filesystem mount or arbitrary path access is permitted. Every
model request MUST include the full instruction bodies of required skills.
Optional skills MUST advertise metadata and use native framework progressive loading
for selected bodies and bounded non-executable resources. Skill loading MUST be
bounded per run and MUST NOT provide script execution, credentials, administrative
commands or additional capability/scope grants. Malformed declarations MUST produce
operator definition diagnostics and invalid declared skills MUST fail closed before
execution. Agents without bindings MUST retain existing behavior. Dolphin's required
writing guide MUST migrate from static composition to this mechanism while retaining
its mission, output contract and independent publication controls. Runtime skill
packaging MUST preserve the original operational pin and exclude Lighthouse-only
methods and all retired agent-toolkit content.

## Rationale

Reuse verified methods across animals without confusing method availability with
actual model context or operational authority.
