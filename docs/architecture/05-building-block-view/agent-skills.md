# Per-agent pinned skills
<!-- pdac:cite id="FR-SHEPHERD-HOME-ASSISTANT-SKILL" digest="sha256:6ae6d544cb8721c7a2c5aab8fad3805062523a6c4df974e5c58b87d987c15923" -->

<!-- pdac:cite id="UC-CONFIGURE-AGENT-SKILLS" digest="sha256:bd9b57e0105a44d9fec380d2a6eb4b26ceb08d40048cb46bd65253b3c15968c6" -->
<!-- pdac:cite id="FR-AGENT-SKILL-BINDINGS" digest="sha256:cf53bbfabe90b4870f10ae128bdb7fd5294d3d3b8d828aa6a2abdacae43b59a6" -->
<!-- pdac:cite id="BR-KERNEL-IDENTITY" digest="sha256:401c53202b45395785dd533a7d3a5a309b9b439efe8b5e5cba16abbd27fa86bc" -->
<!-- pdac:cite id="BR-EXACT-GRANTS" digest="sha256:3c591f61727c3379805e3ed2c9b40294d3c17fca58a5dbb226f5209d42ce3fe8" -->
<!-- pdac:cite id="BR-BOUNDED-EXECUTION" digest="sha256:396fefadab6ad5d5b4e12c0746db5cfa60fc2043d270d5ab90beb49457684c5d" -->
<!-- pdac:cite id="BR-DEFINITION-NO-GRANTS" digest="sha256:199793379371b12ab40612025350cb5a44c2817ecba78a9b456647909e884059" -->

The locally applied
[Product Change](../../product/changes/completed/chg-agent-skill-bindings/change.md)
records the exact approved scope. Implementation, review, local runtime refresh and
real-model qualification remain distinct evidence.

```mermaid
flowchart LR
  P[Original operational skill lock and source files] --> B[Trusted bounded catalog builder]
  B --> C[Integrity-checked JSON snapshot]
  D[Agent definition required and optional names] --> G[Gateway binding validator]
  C --> G
  A[AgentHost kernel identity] -->|Authenticated agent metadata request| G
  G -->|Selected bundles only| S[In-memory native MAF AgentSkillsProvider]
  S --> R[Required bodies before every model request]
  S --> O[Optional metadata and bounded native resource reads]
  R --> M[Existing model admission and inference]
  O --> M
```

The trusted operator retains the full shared catalog. A generated JSON snapshot is
built from the existing 18 operational skills at v0.2.1, commit
`a759761f1ce17328a7b46e1836cfe2cec3510365`, with the original lock's file hashes
and licenses. No mutable upstream fetch, copied retired content or Lighthouse-only
method enters the runtime snapshot. Build-time and runtime integrity/size checks
bound the catalog, selections and individual resources. The current selection
limits are eight bindings, 32 KiB per bundle, 64 KiB combined selected content and
24 KiB combined required content.

`agent.json` may declare `skills.required` and `skills.optional`; absent declarations
preserve prior behavior. The gateway validates known names, uniqueness and finite
limits before startup/definition activation, and delivers only selected bundles on
the kernel-authenticated agent metadata path. `skillCatalogFile` in operator runtime
configuration is an absolute trusted snapshot path. The catalog is not mounted
inside agent containers and no agent-provided filesystem path is opened.

AgentHost uses Microsoft Agent Framework 1.28's native AgentSkillsProvider with an
in-memory selected-content backend. Required instruction bodies and bundled text references are included before
every model request, including continuations after tool calls. Optional metadata is
advertised; native `load_skill` and `read_skill_resource` progressively retrieve
selected bodies/resources within finite per-run reads. Script execution is absent;
method text cannot grant gateway tools or override exact independent policy.

A native loading attempt for unselected, corrupt or oversized content fails closed.
Eight dynamic skill reads per assessment prevent tool loops, and configured model/input/run budgets and any explicit token ceilings continue
to apply. Evidence must inspect actual model inputs, not merely catalog presence or
a declaration that a development assistant read a skill. Supplied guidance does not
prove model compliance, editorial quality or human acceptance.

Dolphin's mission/editorial brief remains its agent instructions; the reusable writing
guide moves from static composition to `skills.required`. This avoids maintaining a
separate composer per animal. Existing animals without bindings need no catalog
access and retain their previous behavior. The existing JSON editor handles edits;
this slice adds diagnostics rather than a new UI application. Rollback restores a
matching prior image/configuration/definition while idle, preserving independent
policy and private agent state. Publication and schedules do not change.

See the [operations guide](../../operations/agent-skills.md).

## First-party household guidance

The Home Assistant skill is maintained in Herd under `skills/home-assistant` and
embedded as a read-only resource in `Herd.Core`. The gateway resolves that explicit
name from its own reviewed assembly and uses the existing bundle integrity, size,
selection and native MAF delivery contracts. An external snapshot containing the
same selected name is rejected instead of shadowing assembly-owned guidance.
The original operational lock and exported catalog remain unchanged. No general
plugin loader, additional configuration path, script tool or Home Assistant write
authority is introduced. Guidance about managing a device applies only when an
authorized typed action tool is actually available; today's household adapters
remain read-only.
