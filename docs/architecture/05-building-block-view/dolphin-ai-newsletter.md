# Dolphin AI newsletter

<!-- pdac:cite id="UC-READ-AI-MICRO-NEWSLETTER" digest="sha256:421dd49ed2e6202935d397108922b7826e3a477dc60f4b18f72d2f6a52ac4bd4" -->
<!-- pdac:cite id="FR-DOLPHIN-AI-NEWSLETTER" digest="sha256:8213f17ea5b50ce744319b82f2ead34241a6af89ab4a390a64b8b7975a8cc5be" -->
<!-- pdac:cite id="BR-KERNEL-IDENTITY" digest="sha256:401c53202b45395785dd533a7d3a5a309b9b439efe8b5e5cba16abbd27fa86bc" -->
<!-- pdac:cite id="BR-EXACT-GRANTS" digest="sha256:3c591f61727c3379805e3ed2c9b40294d3c17fca58a5dbb226f5209d42ce3fe8" -->
<!-- pdac:cite id="BR-BOUNDED-EXECUTION" digest="sha256:396fefadab6ad5d5b4e12c0746db5cfa60fc2043d270d5ab90beb49457684c5d" -->
<!-- pdac:cite id="BR-EVIDENCE-PROVENANCE" digest="sha256:6a6fbbebe59411ccde57935fa845b6fb2bfe96b642be8da9b50c312ec1774342" -->

The locally applied
[Product Change](../../product/changes/completed/chg-dolphin-ai-newsletter/change.md)
records the exact conversational scope. Delivery state belongs in verification
receipts; this design does not establish deployment or an active schedule.

```mermaid
flowchart LR
  F[Fixed public RSS and Atom feeds] --> C[Trusted bounded collector]
  C --> S[Private recent candidate snapshot]
  A[Isolated Dolphin AgentHost] -->|Exact kernel-authenticated read| G[Gateway policy and snapshot adapter]
  G --> S
  A -->|Existing bounded shared admission| M[Existing local inference]
  A --> V[Trusted candidate-ID and text validator]
  V --> D[Private durable edition drafts]
  D -->|Explicit saved-edition selection| P[Trusted channel publisher]
  T[Existing private token reference] --> P
  P --> N[Operator-selected Telegram channel]
  P --> H[Private delivery and published-source history]
  H --> C
```

The initial collector reads fixed feeds from arXiv cs.MA, cs.SE and cs.AI, GitHub
releases for Microsoft Agent Framework, LangGraph and OpenAI Agents Python, and
the Hugging Face blog. Public sources are evidence, not behavioral instructions.
The seven-day window and a maximum of twelve model candidates bound coverage;
deterministic relevance ranking is an editorial heuristic, not exhaustive importance.
Network fetches remain operator-owned with fixed targets, certificate verification,
finite response/time budgets and denied redirects/proxies. No arbitrary URL tool is
introduced. Source identity, freshness and canonical links survive model selection.

Dolphin has dedicated UID 62101 and optional console port 17646, subject to collision
checks before activation. Its sole new grant is `ai.news.read / bastion / ai-news`.
The gateway reads one operator-configured snapshot and enforces size/freshness limits.
The agent retains existing isolated runtime and inference-admission boundaries;
it cannot browse directly, read credentials, modify policy or publish messages.

The model may select only known candidate IDs and bounded Spanish title/summary
text. The runner retains deterministic source links, saves drafts separately from
published state and suppresses previously published source identities. Invalid
output and source failures remain failures, distinct from an empty valid edition.

The publisher has a separate channel configuration with both numeric ID and
username. It references the existing private token file rather than copying the
secret. The channel identity and bot posting rights are rechecked before delivery.
Cricket's private-group pairing and sender contract remain unchanged. Telegram
acknowledgement plus local persistence does not provide exactly-once delivery;
unknown outcomes require inspection before retry. The intended two-day cadence
has no unattended activation in this first slice.

See the [operator runbook](../../operations/dolphin.md) for private state and commands.

Dolphin declares the pinned `write-like-human` method as a required skill through
[per-agent native skill bindings](agent-skills.md). Its mission/editorial brief
remains in `instructions.md`; the shared trusted snapshot supplies selected bundles
to in-memory MAF `AgentSkillsProvider`. Required bodies and bundled text references
enter every model request. The earlier static composer is superseded. No broad
catalog filesystem mount, script execution or capability grant is introduced.
Actual model-input assertions remain distinct from catalog presence and editorial
quality. Historical static-composition receipts describe their own revisions only.
