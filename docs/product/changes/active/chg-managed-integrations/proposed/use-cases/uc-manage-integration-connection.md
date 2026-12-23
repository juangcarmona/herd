---
id: UC-MANAGE-INTEGRATION-CONNECTION
type: use-case
title: Manage a scoped integration connection
status: draft
primary-actor: ACT-HUMAN-OPERATOR
governed-by:
  - BR-EXACT-GRANTS
  - BR-KERNEL-IDENTITY
  - BR-EVIDENCE-PROVENANCE
---

## Goal

Connect an approved external system and understand which operations are ready
for a specific workload.

## Trigger

The operator selects a supported integration contract.

## Preconditions

A reviewed contract and an operator-authorized destination and credential
reference exist.

## Main Flow

1. The operator configures a connection and selects reviewed operations.
2. The operator checks contract and connection readiness.
3. The authority owner grants exact operations to eligible recipients separately
   from the connection configuration.
4. The operator verifies one permitted operation and inspects the result.
5. The operator can disable or revoke the connection.

## Alternative Flows

A connection can be inspected and verified within its existing authority before
being made eligible for agent use.

## Failure Conditions

A change in the approved contract, denied scope, unknown endpoint, unavailable
provider or revoked credential remains visible and blocks affected work.

## Postconditions

The operator knows the enabled operations, effective scope and last verified
outcome. Agents receive bounded results within their assigned grants.
