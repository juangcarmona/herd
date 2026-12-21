# Continuing conversations with the pack

<!-- pdac-scope: cited -->
<!-- pdac:cite id="UC-PACK-CONVERSATION" digest="sha256:d018a4b702be8faf91845101c7b9f99f390046c3bce6518c08b98ffca8096cc1" -->
<!-- pdac:cite id="UC-PACK-CONSULTATION" digest="sha256:6500ab668bbda889e84e8271093681b1e3f091b228caf81167a11a9ed64661dc" -->
<!-- pdac:cite id="UC-PACK-QUESTION" digest="sha256:3aba6638cc44147cee65645a091e56ba26c0de17239a36178b9ffd02310b5ee1" -->
<!-- pdac:cite id="UC-HOUSEHOLD-CONNECTION" digest="sha256:0d2f8c0456af2e60786da655b2a7311595691360bb998356106fa45196cb2dad" -->
<!-- pdac:cite id="UC-READ-ROUTINE" digest="sha256:8a9772e1c1939bc538b3f5e3b382ff02e2f47b1bd27c0fd6fe797ebf0de83e79" -->
<!-- pdac:cite id="FR-PACK-PROGRESS" digest="sha256:7ad106d3a92761fdd4b379504c807df46e6fb23b278b523cbbf65235e8dea80a" -->

The owner approved the bounded pack conversation outcomes on 2026-12-14/15. ProductShape materialized [CHG-PACK-CONVERSATIONS](../../product/changes/completed/chg-pack-conversations/change.md). Delivery is tracked in Herd #29 and the [archived OpenSpec change](../../../openspec/changes/archive/2026-12-15-pack-conversations/design.md). Implementation and runtime qualification remain distinct.

```mermaid
flowchart LR
  U[Shared trusted LAN operator] --> P[Gateway conversation and question state]
  P --> Q[Durable recipient work claims]
  Q --> O[Owl authenticated worker]
  O -->|Exact communication policy| P
  Q --> S[Specialist authenticated worker]
  S --> G[Existing exact source grants and deterministic adapters]
  O --> I[Existing shared inference admission]
  S --> I
  U --> R[Confirmed read only routines]
  R --> Q
```

The gateway keeps ordered public messages, question choices and dispatch state in private atomic storage. Pack turns describe dispatch and parent/child relationships; actual executions remain in the existing ExecutionLedger, with unchanged admission, budgets, source authorization and cancellation. Standalone task history and the Hawk–Spider investigation remain compatible. Pack configuration is opt-in and does not change policy by installing a definition.

Owl has no direct household or network authority. Its typed consultation tool requires a manifest request, an exact principal grant for `agents.consult/bastion/specialists`, and an independent sender/recipient communication pair. Each recipient claims work under kernel peer credentials and receives its own ledger ticket. A caller cannot provide another identity or complete a sibling's claim. Consultation is non-recursive and has a finite child allowance. A child receives its focused question and its own clarification context, rather than automatically receiving the whole parent transcript.

Each public operator message starts a bounded native MAF run with explicit context. A context reset excludes earlier exchanges from future prompts without deleting retained answers. Context construction omits whole exchanges with an explicit omission count and never clips stored answers. The shared trusted-LAN workspace has no per-user confidentiality; this increment does not claim selective privacy between family members.

Structured questions checkpoint state and release the agent run. An accepted answer queues a continuation with the recorded choice. A parent waiting for a specialist clarification also checkpoints, freeing its worker. A restart marks actively claimed work uncertain and never automatically replays it; explicitly checkpointed questions remain answerable. Stop cancels a root and its children, queue retains a separate message, and steer is consumed at the post-model boundary before a final result is committed.

Routines require an explicitly configured timezone, confirmed schedule and read-only specialist. Each local daily slot is durable and admitted once; missed slots before creation/resume are not replayed. Spring gaps use the first valid minute and autumn repeats use the first occurrence. Routine tools are filtered again at the gateway, questions and consultations are unavailable, and source outcomes are recorded by the trusted adapter path. No read or any unavailable read prevents a no-news success. Repeated unavailable/failure outcomes pause a routine. Routine definitions and source grants remain separate; HouseholdWrites stays disabled.

The existing model infrastructure is external and unchanged. Waiting for a specialist or a person holds no inference slot. Cancellation retains existing inference quarantine behavior; a closed HTTP request does not prove upstream computation stopped.

## Unified operator presentation

The control plane serves one browser shell for Conversations, Agents, Activity and
Settings. Fragment routes preserve selected identifiers without sending content
in URLs. The conversation module retains the existing pack commands; a lazily
mounted editor/history module retains the existing catalog and investigation
commands. Their DOM state stays mounted across views, preserving in-page drafts.
AgentHost pages and APIs remain compatible diagnostics rather than the primary
navigation path.

The added `/operator/agents/{name}/telemetry` read uses the same bounded metadata
projection as the agent telemetry endpoint. It resolves a registered agent on the
trusted operator transport, without creating an agent principal, claiming work or
performing an observation. Existing middleware denies operator routes to Unix-socket
agent callers. Metrics retain their original windows and unknown-value semantics.

The 2026-12-16 owner request selected conversation-first navigation and English UI
text, with language preference deferred. This presentation change preserves the
accepted conversation, history, definition and source-authorization contracts; it
adds no household access, deployment or new execution authority.

## Live public progress

The gateway selects provider SSE only for a kernel-authenticated execution that
belongs to an active pack turn. It reconstructs the existing non-streaming MAF
completion, including fragmented tool calls and optional measured usage, while
projecting only public content deltas into private bounded model-cycle history.
Private reasoning and tool arguments are excluded. This projection does not add
model context, source permission or shared telemetry payloads.

The operator reads current conversation snapshots through a separate bounded SSE
subscription. Browser disconnect/reconnect does not cancel or replay model/source
work. Canonical answer commitment, execution closure and model quarantine retain
their existing authority. Truncated previews and interrupted provider streams
remain explicitly incomplete; recovered active cycles are not replayed.

See the [delivery design](../../../openspec/changes/live-pack-timeline/design.md)
for framing, history limits, operator controls and qualification scope.
