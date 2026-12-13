# Per-agent runtime skills

Agent definitions can select required and optional methods from Herd's shared
pinned operational catalog. Required guidance is supplied on every model request;
optional skills load through native Microsoft Agent Framework tools when needed.
These selections grant no operational capabilities or credential access.

## Trusted catalog

The existing operational lock remains `.agents/skills.lock.json`: 18 skills from
`juangcarmona/skills` v0.2.1, commit
`a759761f1ce17328a7b46e1836cfe2cec3510365`. Keep the original file hashes and licenses.
Lighthouse-only methods and all retired agent-toolkit content are excluded. This
feature installs or upgrades no skill.

Build the catalog snapshot from the reviewed checkout:

```bash
python3 run/verify_skills.py
python3 run/build_skill_catalog.py
```

The builder produces ignored `.state/runtime-skills.json`; the runtime gate and
image build also regenerate it. Do not edit the generated artifact by hand. Configure
`skillCatalogFile` in the trusted operator runtime JSON as its absolute path for
a host gateway; image/deployment configuration must point to the matching artifact
available to that gateway. Keep the whole catalog outside agent containers.

The gateway validates integrity and bounds, then returns only the authenticated
animal's selected bundles in its `/agent` metadata response. It never lets an
agent choose a catalog path. The current limits are eight selected skills per
agent, 32 KiB per bundle, 64 KiB for selected bundles combined and 24 KiB for required
content combined. Invalid or missing declared skills fail closed before execution.
An absent catalog configuration preserves legacy agents without skill bindings;
an agent declaring skills still requires a valid catalog.

## Agent definition

Use the existing agent JSON editor or review the source definition. For example,
Dolphin requests its writing method as required:

```json
{
  "skills": {
    "required": ["write-like-human"],
    "optional": []
  }
}
```

This fragment belongs inside the complete `agent.json`; retain the rest of the
manifest, capability requests, nodes and budgets. Names must exist in the pinned
snapshot, appear only once and be classified as required or optional. The existing
editor reports malformed declarations. Saving a valid definition and activating
it are separate operations; follow the existing
[agent-definition workflow](agent-definitions.md) while the runtime is idle.

## Model context and progressive loading

AgentHost uses an in-memory native `AgentSkillsProvider` with `AgentInlineSkill`
bundles. Required instruction bodies and their bundled text references are included
before every model request, including requests after a tool call. Reusable required
guidance precedes the agent mission, which retains its exact output contract and
evidence constraints; editorial qualifications belong inside that output. Optional metadata
is advertised; native `load_skill` and `read_skill_resource` expose only selected
bodies and resources. A fixed limit of eight dynamic skill reads per assessment
bounds progressive loading separately from the capability gateway tool budget.
Existing model iterations, deadlines, input/output and reserved-token budgets apply.

Script files are excluded from the snapshot and no execution tool is added. Skill
text cannot grant capabilities, change scope or policy, browse arbitrary URLs,
read credentials or publish messages. Tools remain independently authorized by
kernel identity and exact operator grants. There is no shared catalog mount.

Dolphin's `instructions.md` now owns only its mission and editorial brief. Its
required binding supplies the reusable writing guide through native context;
the old static composer and separate `mission.md` are removed. A new animal can
choose a different subset without a dedicated composition script. Agents omitting
`skills` retain their existing behavior.

## Verification and recovery

Run `./run/check.sh` and independent review before promotion. Synthetic qualification
must inspect actual model inputs across a continuation, exercise native optional
loads, reject unselected/path/script reads and exhausted budgets, and cover corrupt
catalogs, invalid edits and agents without bindings. An installed catalog alone is
not evidence that guidance reached the model; supplied guidance alone does not
establish writing quality or human editorial acceptance.

A separately requested real-model smoke remains bounded to at most two model
requests with 512 output tokens each. It does not publish to Telegram. Supervised
local Dolphin refresh does not activate a publication schedule or alter the model
server. Record implementation checks, exact-revision runtime refresh, smoke and
human acceptance as separate facts.

On invalid catalog or binding startup, restore a matching reviewed catalog and
manifest rather than silently dropping the declaration. To roll back, restore the
previous image, runtime configuration and compatible definitions while idle,
preserving private state and independent policy. Old images do not understand new
bindings; rollback must include the corresponding definition change. The historical
[static-writing receipt](../engineering/dolphin-writing-verification.md) records
the earlier mechanism and is not qualification of native loading.
