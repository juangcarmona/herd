---
id: SB-DENY-UNGRANTED-READ
type: structured-behaviour
title: Deny an ungranted resource read
status: draft
illustrates:
- BR-EXACT-GRANTS
given:
- An authenticated specialist has requested a capability
- Independent policy has no grant for the requested resource
when: The specialist requests that resource
then:
- The product denies the request
- The infrastructure adapter is not invoked
provenance:
  source: tests/Herd.Platform.Tests/Program.cs
  confidence: high
  recovered-from: documentation
---

## Intent

A requested capability does not independently authorize access.

## Boundaries

No model or infrastructure mutation is required.
