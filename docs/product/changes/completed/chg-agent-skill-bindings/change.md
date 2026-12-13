---
id: CHG-AGENT-SKILL-BINDINGS
type: product-change
title: 'Bind required and optional pinned methods to each agent'
status: applied
base-revision: 'dcb5246d904146969f84700a18045a359ac2ba48'
operations:
  add:
    - UC-CONFIGURE-AGENT-SKILLS
    - FR-AGENT-SKILL-BINDINGS
  modify: []
  remove: []
---

## Problem

Agents need selected, versioned methods at runtime. Dolphin's static composition
can supply one writing guide, but cannot express a shared catalog with independent
required and optional selections per animal or progressive resource loading.

## Intended Product Outcome

The operator binds required and optional skills to an agent from the existing
verified shared operational catalog. Required instruction bodies are included before
every model request; optional skills advertise metadata and load their bodies and
resources progressively. Native runtime loading is bounded to that agent's validated
selection and cannot grant tools, execute scripts or expose other catalog content.
Agents with no bindings retain their behavior. Dolphin adopts a required writing
skill without changing its newsletter or publication authority.

## Rationale

In the current conversation the owner explicitly accepted the proposed evolution:
a shared pinned catalog, per-agent required/optional bindings and native Microsoft
Agent Framework progressive loading, with required guidance always in context.
The request authorizes implementation and necessary local ProductShape apply of
this exact scope. It does not approve unrelated Product Changes or widen grants.
The original operational catalog pin remains unchanged; Lighthouse-only methods
and the retired agent-toolkit remain excluded from runtime packaging.

## Affected Product Areas

Operator agent definitions and bounded runtime instruction/resource delivery.
Existing kernel identity, independent exact grants and execution budgets remain.

## Open Questions

Human assessment of the resulting writing quality remains distinct from verifying
that the intended skill bytes reach each model request. No catalog upgrade is proposed.

## Product Acceptance

Required bodies reach every model request; optional metadata and native loading
expose only selected skills and bounded non-executable resources. Missing,
corrupt, unknown or invalid declared bindings fail closed at validation/startup.
The JSON editor reports malformed bindings. Existing agents without bindings work
as before and changing a skill selection does not change any capability grant.

## Out of Scope

Script execution, arbitrary catalog paths, broad catalog mounts, skill installation
or upgrades, new permissions, new UI applications, external publication or schedule
changes, model-server modifications and new remote deployments. Synthetic testing
and supervised local Dolphin refresh are permitted; a separate real-model smoke is
bounded to two requests with 512 output tokens each and sends no Telegram messages.
