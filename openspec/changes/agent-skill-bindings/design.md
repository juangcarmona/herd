<!-- pdac-scope: cited -->

<!-- pdac:cite id="UC-CONFIGURE-AGENT-SKILLS" digest="sha256:bd9b57e0105a44d9fec380d2a6eb4b26ceb08d40048cb46bd65253b3c15968c6" -->
<!-- pdac:cite id="FR-AGENT-SKILL-BINDINGS" digest="sha256:cf53bbfabe90b4870f10ae128bdb7fd5294d3d3b8d828aa6a2abdacae43b59a6" -->
<!-- pdac:cite id="BR-KERNEL-IDENTITY" digest="sha256:401c53202b45395785dd533a7d3a5a309b9b439efe8b5e5cba16abbd27fa86bc" -->
<!-- pdac:cite id="BR-EXACT-GRANTS" digest="sha256:3c591f61727c3379805e3ed2c9b40294d3c17fca58a5dbb226f5209d42ce3fe8" -->
<!-- pdac:cite id="BR-BOUNDED-EXECUTION" digest="sha256:396fefadab6ad5d5b4e12c0746db5cfa60fc2043d270d5ab90beb49457684c5d" -->
<!-- pdac:cite id="BR-DEFINITION-NO-GRANTS" digest="sha256:199793379371b12ab40612025350cb5a44c2817ecba78a9b456647909e884059" -->

## Architecture authority

The canonical design lives in
[the building-block view](../../../docs/architecture/05-building-block-view/agent-skills.md).
The operator builds a bounded integrity-checked catalog snapshot from the original
operational lock. The gateway validates manifest selections and exposes only the
authenticated agent's bundles. AgentHost supplies those bundles to native MAF
AgentSkillsProvider in memory without mounting the catalog.

## Context and tool behavior

Required bodies are inserted before every actual model request, including requests
after tools. Optional metadata advertises selectable guides; native `load_skill`
and `read_skill_resource` expose only selected bounded bodies/resources. Such reads
are finite per run and cannot invoke scripts, grant capabilities or reveal credentials.
Changing skill selections remains separate from independent policy authorization.

## Migration and limits

Dolphin keeps its mission/editorial brief and replaces generated embedding with a
required writing binding. Agents omitting bindings preserve their current behavior.
Unknown, duplicate, corrupt or oversized declared content fails closed; existing
JSON-editor diagnostics surface malformed edits. A fixed snapshot makes runtime
supply reproducible; it does not establish editorial quality or human acceptance.
Native loading is deliberately in memory, avoiding a shared filesystem mount,
arbitrary imports, a second skill installation system or a script runner.
