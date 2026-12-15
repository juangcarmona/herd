# Per-agent runtime skills

Agent definitions can select required and optional methods from Herd's shared
pinned operational catalog. Required guidance is supplied on every model request;
optional skills load through native Microsoft Agent Framework tools when needed.
These selections grant no operational capabilities or credential access.

Shepherd also selects Herd's first-party `home-assistant` skill as required.
Its source is [SKILL.md](../../skills/home-assistant/SKILL.md); the reviewed
gateway assembly embeds its exact bytes and supplies the selected bundle through
the same native MAF path. This adds no mutable filesystem import or catalog mount.
The original 18-skill lock, hashes and export remain unchanged. A pinned external
catalog cannot replace the packaged `home-assistant` name. Deploying a new skill
version requires a matching gateway assembly; rolling back also requires the
previous Shepherd definition if that gateway does not support this name.

The skill covers room-based reads, ambiguity, freshness and the procedure for
authorized device changes. Current typed Home Assistant tools support sensor reads;
no action tool is added by this change. A write request must explain that it was
not executed. A real device change needs a separately implemented and authorized
tool, its exact device/operation grant, and state verification. The existing
[private API configuration](home-assistant-api.md) still needs an actual credential,
permitted sensor IDs and independent grants before a fresh household read works.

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

## Qualification observed on 2026-12-13

Implementation revision `a96c79d1d1cfa98ab3ceba78ee8c6ee84c348913` passed the complete
`./run/check.sh`: 156 compatibility checks, 111 platform assertions, 72 collaboration
assertions, 56 collector tests and 99 other Python tests; 16 existing ProductShape
warnings remain. Independent adversarial review in a separate checkout found no
remaining defects on this revision and independently reran the native integration
checks. Synthetic tests inspect required content across actual MAF continuations,
optional skill/resource loading, unassigned/traversal/script denials and the eight
read limit. Six temporary containers passed distinct identity, isolation, default
deny, MAF round trips, restart persistence and shared inference peak one checks.

Two initial bounded real-model probes failed the JSON output contract on a
synthetic article with no substantive excerpt. The model correctly refused to
invent a contribution but added commentary outside the JSON. Required guidance
now precedes the agent mission, with an explicit output-contract boundary; a
continuation regression preserves that ordering. The final separate isolated
Qwen4 smoke returned exactly `{"items":[]}`, used two completed model requests,
one authorized synthetic snapshot read and 9,079 actual tokens, with a 512 output
token cap per request. Each probe was bounded to at most two model requests. This
qualifies empty evidence and format handling, not newsletter editorial quality.

The supervised local refresh uses image `herd-agent:native-skills-a96c79d`, ID
`sha256:c9bbaa33d23d13e40e9a04f134d992fea4a4057483a11f201c2714769c0cd50c`.
The host gateway package DLL SHA-256 is
`72731acec617af86d1d11bdb397f0016ba77463672e7d3478fa3bf276e97c812`;
the generated catalog SHA-256 is
`87472ccca90de0f8dbf369232f2ba9a58089487e97bc572cb174aca8f640a5e3`.
All six existing agent health endpoints recovered at private LAN
`192.168.0.3:17641` through `17646`. Kernel-authenticated `/agent` reads confirmed
only Dolphin receives `write-like-human` as required, with its original body hash
and two text references; other animals receive no skill bundles. Dolphin's mission
hash also matched reviewed source. The inference service retained PID `974916`.

Private operator configuration changed only `agentsDirectory` and
`skillCatalogFile`; peer policy, grants and inference settings were compared
unchanged. Prior service drop-ins and configuration are backed up privately.
There was no Telegram send or edit: Dolphin's edition store still contains the
same single published edition. No new publication schedule was activated.
Main integration, hosted CI and human editorial acceptance remain separate.

The smallest process correction is the continuation test that keeps reusable
skill guidance before the mission and asserts the exact-format boundary. It
checks this integration behavior without rewriting the pinned skill itself.
