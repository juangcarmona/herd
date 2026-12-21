---
title: Building block view
arc42-section: "05"
description: The static decomposition of the system into building blocks.
---

# Building blocks

[Shared telemetry](telemetry-stack.md) describes the optional OTLP export and
exact-grant Grafana query boundary, including principal-owned trace inspection.

```mermaid
flowchart LR
  subgraph Agents[Untrusted independent agent processes]
    A[Generic AgentHost: MAF, manifest, own state]
  end
  subgraph TCB[Trusted capability boundary: separate process]
    G[UDS kernel identity and rate limits]
    P[Default-deny policy and execution ledger]
    D[Typed deterministic adapters]
    Q[Shared bounded inference admission]
    S[Private receipts and audit]
  end
  A -->|Inherited authenticated UDS connection| G
  G --> P
  P --> D
  P --> Q
  P --> S
  Q -->|Configured profile only| I[Existing local inference API]
  D --> R[Approved infrastructure observations]
```

Physical projects are Contracts, Core, ControlPlane, AgentHost and EdgeRuntime.
Contracts have no MAF dependency. Core implements validation, authorization,
ledgers, admission, adapters, edge registry and simulation. ControlPlane is the
small trusted server; the inference client has no public proxy API. AgentHost
owns MAF orchestration and calls typed gateway tools. EdgeRuntime runs no LLM.

Legacy Suricata/AppHost/Herd.Tests remain separate compatibility projects in the
same solution. They retain the old trusted-operator security model and must not
be confused with the isolated runtime.

The AgentHost console proxies only its own kernel-authenticated metadata endpoint.
The control plane owns bounded inference measurements, execution finish metadata
and audit projections. These contain no raw prompts, responses or credentials.
TaskHistory separately retains bounded public operator questions and responses as
private product state; it authenticates writes against the owning execution. The
operator listener exposes a shared summary index, while agent history projections
include only the authenticated principal. Browser session entries remain a legacy
fallback and are not silently imported. The shared DOM task-card renderer presents
public results and recorded activity without treating them as model instructions. UI polling
never invokes a model or collector, and cannot select another agent principal.

The trusted gateway also owns an optional LAN operator console for agent
definitions. Its TCP routes cannot call agent/inference APIs, and its Unix
routes cannot access administration. The shared private catalog supplies the
gateway identities and Aspire resource definitions at startup. See
[ADR 008](../09-architecture-decisions/008-operator-agent-definitions.md).

[Shepherd Home Assistant reads](shepherd-home-assistant-reads.md) describes
the focused sensor lookup/state tools and their opt-in connection. Product apply,
implementation verification and live promotion remain separate.

The optional [Telegram sender](../../operations/telegram-notifications.md) is a
trusted operator-side integration, outside AgentHost. It keeps its token and
single paired group in private operator storage. Pairing temporarily polls the
Telegram API for a fresh one-time group command; normal operation only sends
notifications. Its optional timer reads the existing private Suricata assessment
and records delivery metadata. No new gateway capability, inbound command route,
model request or infrastructure grant is introduced.

[Cricket conference discovery](cricket-conferences.md) adds an optional isolated
specialist with one exact snapshot read and operator-owned research/notice timers.

[Dolphin AI newsletters](dolphin-ai-newsletter.md) adds supervised recent-source
selection, durable Spanish editions and explicit Telegram channel publication.

[Per-agent pinned skills](agent-skills.md) describes selected required guidance and
native progressive resource loading without granting operational permissions.

[Shepherd delegated DomusMind agenda](shepherd-domus-agenda.md) describes the
trusted read-only connector, private credentials and blocked activation gates.

[Continuing pack conversations](pack-conversations.md) describes Owl, authorized specialist consultations, clarification, explicit context and confirmed read-only routines.

[Read-only node gateway contract](node-observer-contract-proposal.md) records the
owner-approved Node Home slice and the isolated Rust source experiment for issue
#42. The resident client and model-facing inventory tool support per-node resource
queries; actual enrollment and access are tracked in the
[query runbook](../../operations/node-resource-queries.md).
