---
id: UC-CONFIGURE-AGENT-SKILLS
type: use-case
title: Assign required and optional pinned skills to an agent
status: draft
primary-actor: ACT-HUMAN-OPERATOR
supporting-actors:
- ACT-SPECIALIZED-AGENT
bounded-context: BC-AGENT-MANAGEMENT
governed-by:
- BR-KERNEL-IDENTITY
- BR-EXACT-GRANTS
- BR-BOUNDED-EXECUTION
- BR-DEFINITION-NO-GRANTS
---

## Goal

Give an animal the selected reusable methods it needs, with predictable context
and bounded progressive loading, independently of operational permissions.

## Trigger

The operator creates or edits an agent definition and chooses catalog skills.

## Preconditions

A trusted shared snapshot of the existing pinned operational skill catalog is
available. The agent has its own authenticated runtime identity and separate policy.

## Main Flow

1. The operator declares required and optional skill names in the agent definition.
2. The system validates names, uniqueness, catalog integrity and finite content limits.
3. The authenticated agent receives only its selected skill bundles.
4. Required instruction bodies are included before every model request.
5. Optional metadata is advertised and selected bodies/resources are loaded through
   bounded native framework skill tools when needed.

## Alternative Flows

An agent without skill bindings retains its previous instruction behavior. The
operator uses the existing JSON definition editor; no new application is required.

## Failure Conditions

Unknown, missing, corrupt, duplicated or oversized declarations/resources are rejected.
A required skill cannot silently disappear from context. Invalid edits receive
validation diagnostics. No script or arbitrary filesystem path is executable.

## Postconditions

Skill delivery is traceable to the pinned source and agent selection. The binding
changes no independent capability, scope, credential access or publication authority.
