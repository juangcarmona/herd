# Local Dolphin skill pilot

The editorial specialist proposes a small addition to Dolphin's pinned writing
skill. The pilot runs the specialist and Dolphin in isolated AgentHost processes
with private gateways, the native MAF skill provider and the approved local model.
The specialist has no tool grants. Dolphin can read only the supplied synthetic
news snapshot. There is no collector, publication path or production activation.

The comparison uses the pinned and candidate skill with the same model and news
cases. The specialist sees the editorial incident, while the separate fixtures
score expected facts, exact source selection and unsupported claims. Correctly
qualified secondary facts are reported separately as editorial findings.
The pilot records outputs, timings, provider finish reasons and the admitted
skill digests. Qualification requires the candidate to pass every case. A tied
score means the exercise did not demonstrate a measurable improvement.

Build using this checkout and its locked dependencies.

```bash
npm ci --ignore-scripts --no-audit --no-fund
dotnet build src/Herd.ControlPlane
dotnet build src/Herd.AgentHost
```

Choose a new private state directory outside Git. Qualification uses one
specialist completion and at most two completions per Dolphin run across three
cases and two revisions. The pilot pins the credential-free loopback
`qwen4-ninfer` provider, disables reasoning for this exercise and limits output
to 512 tokens per completion. The provider configuration stays unchanged.

```bash
session="$HOME/.local/state/herd-dolphin-pilot"
python3 run/dolphin_skill_pilot.py --directory "$session" qualify
```

Inspect `specialist-output.json`, `candidate.json`, `comparison.json` and
`pilot.json` in the session directory. The trusted local operator approves a
qualified candidate by its full content SHA-256. A fresh process reads the active
selection and passes it through the gateway's existing skill integrity checks.
Rollback restores the exact pinned baseline. These commands affect only the
pilot state and can be repeated after process restart.

```bash
python3 run/dolphin_skill_pilot.py --directory "$session" approve --sha256 <candidate_sha256>
python3 run/dolphin_skill_pilot.py --directory "$session" run-current
python3 run/dolphin_skill_pilot.py --directory "$session" rollback --sha256 <candidate_sha256>
python3 run/dolphin_skill_pilot.py --directory "$session" run-current
```

The operator lock serializes pilot actions. Approval checks the exact candidate
and comparison digests, and the active revision and decision history move in one
atomic state write. The original source catalog, approved runtime definition and
production permissions stay independent of the pilot.

## Connected memory rehearsal

`run/dolphin_memory_exchange.py` publishes the approved synthetic guidance to a
private Yaker space. It hands that exact revision to the editorial specialist,
checks that the recipient cannot read an unrelated private note, verifies an
idempotent receipt, and revokes the handoff. The Yaker native test provisions
both fixture credentials and runs the Herd consumer against disposable storage.
The exchange does not activate or import a skill from Yaker.
