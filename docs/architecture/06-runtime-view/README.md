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
