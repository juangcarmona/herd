# Proposed collaborative evolution

Status: proposed target; no collaborative runtime is implemented by this foundation change. Product intent is draft in [CHG-COLLABORATIVE-HERD](../../product/changes/active/chg-collaborative-herd/change.md), following the owner's retained [brief](../../engineering/herd-direction.md). The existing building block, deployment and security views remain the description of implemented mechanisms.

## Responsibility and trust boundaries

Keep MAF intelligence inside independent AgentHosts. The existing trusted control plane is the first place to evaluate directory queries, communication authorization, durable conversation/mission storage and budget reconciliation. These are domain responsibilities, not a mandate for separate microservices. Infrastructure tools continue through exact independent gateway policy; communication permission cannot issue infrastructure grants. Evaluate relational persistence and an existing broker against actual delivery requirements before introducing either dependency.

```mermaid
---
title: Proposed collaboration responsibilities
---
flowchart LR
  accTitle: Proposed collaboration responsibilities
  O[Authorized operator - identity decision pending] --> W[Proposed Herd Web journey]
  W --> C[Existing control plane - proposed conversation APIs]
  H[Existing isolated Hawk] -->|Authenticated request - proposed| C
  C -->|Authorized inbox - proposed| S[Existing isolated Spider]
  S -->|Existing exact capability policy| G[Gateway and deterministic adapters]
  C --> D[Proposed durable conversations and mission budgets]
  H --> I[Existing shared inference admission]
  S --> I
```

```mermaid
---
title: Proposed bounded Hawk to Spider exchange
---
sequenceDiagram
  accTitle: Proposed bounded Hawk to Spider exchange
  participant O as Operator
  participant C as Proposed conversation service
  participant H as Isolated Hawk
  participant S as Isolated Spider
  participant G as Existing gateway
  O->>C: Authorized connectivity objective
  C->>H: Bounded conversation work
  H->>C: Transport-derived request to Spider
  C->>C: Check exact communication permission and parent budget
  C->>S: Authorized expiring request
  S->>G: Independently authorized connectivity read
  G-->>S: Scoped observation with source and freshness
  S-->>C: Structured result and evidence references
  C-->>H: Correlated result
  H-->>C: Supported synthesis and terminal state
  C-->>O: Inspectable public history
  Note over H,S: No inference slot retained while waiting
```

On duplicate delivery return the retained content-bound result; changed content with the same key is rejected. On interruption reconcile durable state before retrying. Unknown upstream model termination retains existing quarantine. Cancel closes eligible pending work and prevents new child admissions. Never recover a mission by blindly replaying infrastructure operations.

## Candidate language boundaries

Agent Management and Directory share identity terminology; Communication owns transport envelopes and delivery state; Commons owns conversation membership and visibility; Missions owns objectives, tasks, ledgers and shared budgets. Knowledge owns classification/provenance; Observability supplies time-bound samples; Incident Management groups anomalies; Evaluation compares outcomes. Identity and Policy Enforcement remain independent authorities. Inference Management consumes Bastion serving and does not own it. These language boundaries do not decide deployment topology.

## Design implications from primary references

- [Designing Multi-Agent Systems](https://multiagentbook.com/) covers design, evaluation and distribution. Herd implication: stage orchestration complexity and measure collaboration on local fixtures; this is a design inference, not efficacy evidence.
- [AutoGen Studio](https://www.microsoft.com/en-us/research/publication/autogen-studio-a-no-code-developer-tool-for-building-and-debugging-multi-agent-systems/) describes declarative definitions, experimentation and debugging. Herd implication: extend the existing validated definition editor and execution inspection before a visual workflow designer; do not adopt AutoGen as another intelligence framework.
- [Magentic-One](https://www.microsoft.com/en-us/research/articles/magentic-one-a-generalist-multi-agent-system-for-solving-complex-tasks/) separates task planning and progress assessment. Herd implication: persist explicit Task/Progress Ledgers and stagnation termination for the later Council; no autonomous replanning in the first journey.
- [Magentic-UI](https://www.microsoft.com/en-us/research/publication/magentic-ui-report/) studies human collaboration and oversight. Herd implication: expose public actions, cancellation and exact sensitive-action guards; exclude private chain-of-thought and do not claim its evaluations transfer to Herd.
- [MAF orchestration documentation](https://learn.microsoft.com/en-us/agent-framework/workflows/orchestrations/) lists sequential, concurrent, handoff, group chat and Magentic patterns. Availability in current docs does not prove API compatibility with Herd's installed 1.28.0 packages. Verify installed APIs for each admitted slice and adapt through authenticated isolated workers.

These pages were read on 2026-12-10. No research repository code or framework was installed. Additional blog/newsletter/presentation references in the owner brief remain a research queue, not evidence already reviewed.

## Decision and evidence gaps

The initial product baseline has been owner-approved and materialized locally. Its canonical security citations are appended below; broader collaborative behavior remains draft. Operator OIDC versus local trusted-LAN prototyping, exact communication scopes, persistence migration, recovery contracts and browser acceptance remain design prerequisites. No new topology, WireGuard termination, provider metric, authenticated human session, broker availability or deployment is asserted. See [first-slice readiness](../../engineering/first-collaboration-readiness.md).

## Applied baseline references

<!-- pdac:cite id="BR-KERNEL-IDENTITY" digest="sha256:401c53202b45395785dd533a7d3a5a309b9b439efe8b5e5cba16abbd27fa86bc" -->
<!-- pdac:cite id="BR-EXACT-GRANTS" digest="sha256:3c591f61727c3379805e3ed2c9b40294d3c17fca58a5dbb226f5209d42ce3fe8" -->
<!-- pdac:cite id="BR-INFERENCE-ADMISSION" digest="sha256:329effd18bccd4239d284eaf4b0e03a39105586517cc8d744d3895f4ae66d383" -->
<!-- pdac:cite id="CON-TRUSTED-LAN-BASELINE" digest="sha256:ae421f6e31b55f441012cb43451862d43e583eedc0e6c2ad1debf0efa7e1c068" -->
