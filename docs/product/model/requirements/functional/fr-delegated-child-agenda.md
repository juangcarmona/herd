---
id: FR-DELEGATED-CHILD-AGENDA
type: functional-requirement
title: Read selected child agendas using a named delegated grant
status: draft
derived-from:
- UC-READ-CHILD-AGENDA
verification:
- scenario: A scoped read returns only the selected children's permitted events for the resolved day.
- scenario: Revoked, expired, wrong-household and wrong-member grants cannot expose agenda content.
- scenario: Read-only credentials cannot perform writes and unknown source status never becomes an empty agenda.
---

## Requirement

Herd MUST derive the specialist identity from kernel-authenticated peer credentials
and require an exact independent policy grant. The model MUST NOT select the
agent identity, household, delegated credentials, member set or arbitrary HTTP
operation. Credentials MUST remain in private trusted-connector storage outside
agent containers, model context and Git. The connector MUST request only
mcp.agenda.read with offline refresh when explicitly consented, preserve token
rotation, and check current source authorization for every fresh read. It MUST
NOT replay stored family payloads after revocation. An unestablished household
time-zone source MUST block a relative-day answer. Successful empty results,
denial, incomplete data and source failures MUST remain distinct. Production
activation MUST require the accepted product boundary, supervised transport and
OAuth verification, and real adult consent. All writes remain excluded.

## Rationale

Answer a bounded household question while preserving source authority and adult
control over exactly which agent can see which children's agendas.
