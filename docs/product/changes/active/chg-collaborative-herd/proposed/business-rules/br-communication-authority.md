---
id: BR-COMMUNICATION-AUTHORITY
type: business-rule
title: Communication is independently authorized
status: draft
---

## Rule

The product MUST derive sender identity from authenticated transport and independently authorize discovery, audience, conversation membership and task requests. Communication MUST NOT grant infrastructure privileges.

## Rationale

Keep a collaborative society governable under failure and untrusted input.

## Examples

A message asking for an ungranted read is denied by the recipient’s independent policy.

## Exceptions

None.
