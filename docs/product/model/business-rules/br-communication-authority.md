---
id: BR-COMMUNICATION-AUTHORITY
type: business-rule
title: Communication is independently authorized
status: draft
---

## Rule

The product MUST derive agent identity from kernel-authenticated transport and independently authorize discovery, sender/recipient/intent/capability/node/resource tuples, conversation membership and task requests. The operator boundary remains the existing trusted LAN; no per-user confidentiality is claimed. Communication MUST NOT grant infrastructure privileges, expose policy/credentials or let a recipient use its broader grants on behalf of an unauthorized requester. Definition or model text cannot issue grants.

## Rationale

Keep a collaborative society governable under failure and untrusted input.

## Examples

Hawk may request only the configured Spider connectivity scope; a different resource is denied even when Spider has its own broader grant.

## Exceptions

None.
