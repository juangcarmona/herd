---
title: Runtime view
arc42-section: "06"
description: Runtime behavior and important interactions between building blocks.
---

# Runtime flows

```mermaid
sequenceDiagram
  participant A as AgentHost
  participant G as Gateway
  participant P as Policy + ledger
  participant D as Adapter
  participant M as Inference broker
  A->>G: UDS connection (kernel UID)
  G->>P: Resolve unique principal and manifest
  A->>G: Begin event (deduplicated)
  G-->>A: Execution ID and deadline
  A->>M: MAF chat through gateway profile
  M-->>A: Model tool request (untrusted)
  A->>G: Typed capability + exact target + idempotency
  G->>P: Scope, grant, arguments, expiration, budget
  alt Allowed
    P->>D: Fixed deterministic operation
    D-->>P: Structured evidence or unknown
    P-->>G: Persist receipt and audit decision
    G-->>A: Structured result
  else Denied or approval required
    G-->>A: Denial; adapter never called
  end
  A->>G: Close bounded run
```

Requests reserve replay state before adapter execution. A crash can leave an
indeterminate receipt; it cannot cause an automatic duplicate action. Same key
with different content is denied. Expired requests never reach adapters.

Cancellation closes the ledger and propagates to queued/active work. An ambiguous
upstream HTTP cancellation persists inference quarantine; deterministic reads and
liveness remain available. Restarts do not silently clear quarantine. Repeated
model failures open a temporary circuit and retries are bounded with backoff.

The simulation exercises fresh monitor evidence → structured proposal → policy →
synthetic incident transition → verification → knowledge/receipt. No natural
language recommendation grants authority.


Served operator queries record their public question in TaskHistory after execution
admission and before inference. A durable public result is stored before returning
it to the caller. The existing run is closed independently in the finalizer. A
storage/capacity failure before question acceptance prevents inference. Restart
marks interrupted public queries uncertain and does not replay them. Individual
and collaborative history are merged only in the trusted-LAN operator read view;
this projection grants no execution, model or infrastructure capability.

## Proposed document answers

- [Household document evidence answers](document-evidence-answers.md)

## Managed routine qualification

- [Cricket source-change trigger](managed-cricket-trigger.md)

## Proposed channel and integration evolution

[Telegram and integrations](./telegram-and-integrations.md) preserves the three context/container/sequence diagrams from the owner's design branch. Channel placement remains proposed; current family admission and receiver ownership are unchanged.
