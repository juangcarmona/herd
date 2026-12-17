---
id: UC-NODE-RUNTIME-OBSERVATIONS
type: use-case
title: Read an enrolled node and its selected runtime instances
status: draft
primary-actor: ACT-SPECIALIZED-AGENT
supporting-actors:
  - ACT-EDGE-RUNTIME
bounded-context: BC-INFRASTRUCTURE-OBSERVABILITY
governed-by:
  - BR-EXACT-GRANTS
  - BR-EVIDENCE-PROVENANCE
  - BR-BOUNDED-EXECUTION
uses-terms:
  - TERM-OBSERVATION
---

## Goal

Obtain permitted host and runtime evidence for one identified remote node without
giving the caller administrative access to that machine.

## Trigger

A caller requests a scoped observation for an enrolled node and selected resources.

## Preconditions

The caller is authenticated by Herd. The node has an independently admitted
identity. Central policy and protected node-local policy authorize the exact read.

## Main Flow

1. Herd binds the authenticated caller and execution to the exact requested node,
   operation and resources, and checks its independent grant.
2. The addressed node verifies the request and its own independent local grant.
3. The node obtains bounded observations from its own permitted host/runtime sources.
4. Herd validates the result's request and node bindings and retains the original
   source time, provenance and freshness.
5. The caller receives the authorized host and runtime projection, distinguishing
   logical service, deployment instance and runtime identity where known.

## Alternative Flows

If the source, connection or current authority is unavailable, the caller receives
an explicit unavailable/unknown result or visibly stale retained evidence. Separate
production and development instances never become interchangeable targets.

## Failure Conditions

Wrong node/resource, missing grants, invalid identity, invalid/expired requests or
changed-content replay are denied before a read. No response invents healthy
state, converts unobserved data to verified facts or refreshes an old sample's age.

## Postconditions

The caller receives only permitted observations and their evidence limitations.
The node's operating state and application data are unchanged.
