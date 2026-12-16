---
id: UC-MANAGE-AGENT-INDIVIDUAL
type: use-case
title: Manage named animal individuals
status: active
primary-actor: ACT-HUMAN-OPERATOR
bounded-context: BC-AGENT-MANAGEMENT
uses-terms:
- TERM-ANIMAL-SPECIES
- TERM-AGENT-PROFILE
- TERM-AGENT-INSTANCE
- TERM-EXECUTION
governed-by:
- BR-DEFINITION-NO-GRANTS
---

## Goal

Create and manage multiple named individuals of the same animal species with distinct identities, personalities, definitions and independently granted authority.

## Trigger

A trusted operator opens Agents to create or edit an individual.

## Preconditions

A trusted operator has access to the private management console. Source permissions remain independently configured.

## Main Flow

1. Choose a stable ID, mutable display name, species and optional exact profile version.
2. Customize personality, instructions, requested capabilities, skills, scope and limits.
3. Validate and save the draft without deploying or granting authority.
4. Review the saved individual and separately request eligible supervised activation.
5. Archive or restore an individual that has no deployed or pending runtime. Preserve its ID and retained history.

## Alternative Flows

Publish a reusable profile version or maintain species defaults. Existing individuals retain their saved definitions and voice. Multiple individuals of the same species remain independently addressable.

## Failure Conditions

Reject stale edits, unknown species/profile versions, identity renames, invalid definitions and archival of deployed or pending agents. Report that deployed agents require supervised retirement; archival does not silently stop containers or revoke grants.

## Postconditions

The catalog survives restart. Each individual retains its own stable identity and exact policy. Requested capabilities, inherited presentation and profile selection grant no authority.
