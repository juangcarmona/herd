---
title: Solution strategy
arc42-section: "04"
description: Fundamental decisions and strategies that shape the architecture.
---

# Solution strategy

Retain the extracted working Herd application to verify behavior before replacement.
Introduce a separate generic AgentHost and out-of-process capability/inference
gateway. Use Linux UDS SO_PEERCRED and independent unique-UID policy, rather than
trusting model arguments or HTTP agent-name headers.

Use deterministic Python collectors already tested in the PoC behind typed
capabilities. Local system reads and cached household projections are working.
No shell strings, generic command tool or real mutable operations are exposed.
The only actuator changes a private synthetic incident during automated tests.

One broker process owns a bounded queue and a locked state directory, serializing
Herd inference across independent AgentHost processes. Run deadlines, limits,
deduplication, bounded retries and quarantine prevent uncontrolled continuation.
No infrastructure-wide concurrency setting is changed.

Start edge integration with authenticated local process contracts, deterministic
observations, local authorization and bounded offline state. Distributed mTLS and
remote installation remain the next verified deployment boundary. RabbitMQ is not
required for the proven flow and has not been introduced.

## Proposed evolution

The [collaborative target](collaborative-evolution.md) is a proposal, separate from the implemented strategy above.
