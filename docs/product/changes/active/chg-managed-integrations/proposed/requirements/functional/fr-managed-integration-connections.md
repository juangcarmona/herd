---
id: FR-MANAGED-INTEGRATION-CONNECTIONS
type: functional-requirement
title: Govern integration connections and approved capabilities independently
status: draft
derived-from:
  - UC-MANAGE-INTEGRATION-CONNECTION
  - BR-EXACT-GRANTS
verification:
  - id: CONFIG-IS-NOT-GRANT
    scenario: Saving a connection with a valid credential does not make an operation available to an ungranted agent.
  - id: DRIFT-DENIES
    scenario: A changed operation or response contract is ineligible until reviewed and verified.
  - id: REVOKE
    scenario: Disabling a connection prevents new operations and blocks disclosure of an unfinished result under withdrawn authority.
  - id: KNOWLEDGE-PROVENANCE
    scenario: A permitted document search returns scoped passages with source references rather than broader document access.
---

## Requirement

Herd MUST distinguish configured, enabled, authorized and verified integration
operations. Each enabled operation MUST be backed by an approved contract and
an independently scoped identity and grant. Operator-owned destination and
credential references MUST remain outside prompts and agent tool arguments.
Unknown operations and incompatible contracts MUST fail closed. Disabling or
revoking a connection MUST take effect before the next operation or disclosure.

## Rationale

Operators can control and diagnose integrations consistently while sources
retain their own scope rules and agents retain least privilege.
