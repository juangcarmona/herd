# Herd software factory process review

Reviewed 2026-12-10 against candidate `4e206ac17cd7e0d00724c8b5a8bd7a51c2f3649c`,
default branch `6861b65ec0f5f57394411abfb03f099e7f44384d`, and installed
Lighthouse SDLC **0.33.0**. Repository: `juangcarmona/herd`, ID **1491140602**.
Two read-only agent reviews covered lifecycle handoffs and delivery-worker controls;
the coordinating review inspected actual GitHub settings and reconciled their findings.
Methods: pinned improve-process, assess-readiness and plan-quality.

Herd can support supervised development today, with the owner as its integration
control. It is not yet a qualified unattended software factory. The missing work
is adoption and demonstrated operation of existing delivery controls, rather than
another orchestrator. Product runtime agents and factory workers are separate
trust domains: Herd's kernel gateway, inference budgets and deployed containers
do not establish delivery-worker isolation, costs or publication authority.

## Current checkpoint — 2026-12-11

This document retains the original review below. The supervised handoffs have
since completed through PR #11, and the owner explicitly authorized agent merges
after independent review and current-head checks. PRs are ready for review by
default. The [native factory qualification](factory-qualification.md) records the
subsequent disabled workflow adoption, installed hosting protection and zero-call
host checks. The real unattended pilot remains incomplete. The owner subsequently clarified
that today has no spending limit; a fresh Herd-only pilot admission is being
prepared while the shared operator pause remains active.

## Observed control state

GitHub observations are a point-in-time read, not a change to configuration.
No secret values, runner host configuration or provider credentials were inspected.
An absent repository runner does not exclude an unrelated external runner; it
means this repository's native worker prerequisites were not demonstrated.

| Surface | Evidence at review | Consequence |
| --- | --- | --- |
| Default branch | `main`, `protected:false`; rulesets `[]`; classic protection returns 404 / Branch not protected | CI and owner-only merging are guidance, not enforced integration controls |
| Actions permissions | Enabled, allowed actions `all`, SHA pinning not required; default token read; Actions PR approval disabled | Good default token boundary; no repository-wide immutable-action policy |
| Activation and execution | Repository variables, registered repository runners and environments each total zero | No observed native factory activation or protected deployment environment; no worker qualification inferred |
| Source control plane | `.lighthouse/sdlc.json` lists routes but roles/adapters are empty; router, implementation and unattended policies/workflows absent | Route names and installed skills do not dispatch work |
| Maintenance | Managed projection exists in candidate; activation requires explicit variables; not listed as a native hosted workflow at inspection | Installation is not operation; later recovery can write issues/branches and needs its own review |
| Current candidate | PR #6 draft, unmerged, author `juangcarmona`, no formal GitHub reviews | Isolated review is useful evidence; it is not an owner approval event |
| Native checks | `verify`, `Verify Lighthouse foundation`, `Reject agent harness signatures`, GitHub Actions App ID 15368 | Successful runs exist; none is required by branch protection |
| CI duplication | Same final head has Herd push run 48574595423 and PR run 48574610373, both successful | Two full suites for one revision; review cost before scaling concurrency |
| Hooks | Managed hook files exist; `core.hooksPath` unset in inspected checkout | Bypassable and not observed activated; do not describe them as enforcement |

Read endpoints: `GET /repos/juangcarmona/herd/{branches/main,rulesets,branches/main/protection}`,
`actions/{permissions,permissions/workflow,variables,runners,workflows}`,
`environments`, `pulls/6`, `pulls/6/reviews`, and the audited head's `check-runs`
and `actions/runs`. These are reproducible through the existing authenticated
GitHub CLI. Only selected non-sensitive metadata was retained here.

## Lifecycle assessment

| Stage | What works | Gap and next handoff |
| --- | --- | --- |
| Intake and admission | Existing #2–#5 link coherent vertical slices; future pauses implementation | Tracker bodies had stale unpublished/apply/permission state. Reconcile current checkpoints and preserve historical receipts. A label alone is not an authenticated admission. |
| Product intent | ProductShape owns the forty approved/applied baseline artifacts; future delta remains separate | #4 needs its narrow functional delta and approval/apply; current security citations alone do not approve durable collaboration. |
| Refinement/readiness | Prototype has concrete journey, denial, budget, cancellation and recovery examples | Settle exact fixture communication scope and persistence/recovery before implementation readiness; preserve the authorized trusted-LAN decision. |
| Design and planning | ArcShape owns architecture; OpenSpec owns delivery, with 39 current citations | Foundation tasks included next-slice product elaboration and worker provisioning. Carry them to #4/#7 without marking them implemented; keep foundation completion bounded. |
| Implementation | Isolated worktrees, pinned methods, preserved compatibility and scoped ownership | Interactive execution still relies on the operator session for reservations, scope and cost; no native producer boundary has been qualified. |
| Verification | One fail-closed full command; 234 .NET assertions, 88 Python tests; current citation and secret regressions | Verification is candidate-owned and mutable. Unattended adoption must protect its complete input closure and run checks independently without credentials. |
| Review/publication | Separate checkout review found and fixed three real defects; final review has no actionable findings | Review is revision-bound. Changing the head requires affected conclusions to be rechecked; multiple agents sharing a model do not establish independent-model verification. |
| Integration | Owner retains approval and merging; final candidate CI is green | No hosting enforcement or separate publisher identity. Do not equate opening a PR with owner acceptance. |
| Post-merge and acceptance | Main push CI exists | No explicit manual-merge → exact merge-SHA CI → outcome/learning → archive/closure handoff existed. The supervised runbook supplies that path. |
| Release, operations and feedback | Container base image is digest-pinned; deployment runbook preserves state and prior service configuration for recovery | Application image is a mutable local tag and host packages are mutable private outputs. Promotion needs exact source/artifact identities and separately authorized acceptance; merge does not authorize deployment, models, grants or repairs. |

## Prioritized findings and dispositions

**F1 — High priority before unattended delivery: enforce integration authority.**
Actual hosting allows direct pushes/merges without required checks or approval.
Owner: repository owner. Review a protection configuration that requires the
full `verify` result for the current candidate, the applicable foundation check,
resolved conversations and an owner decision, rejects force pushes/deletion and
restricts direct updates. Bind required check producers to the observed GitHub
Actions App where supported. Rehearse a failing/pending candidate and unauthorized
direct update before claiming enforcement. Do not merely add a check name and
assume it verifies the intended source.

Resolve publisher identity first: PR #6 is authored by the owner's account.
GitHub does not allow an author to approve their own PR
([GitHub review documentation](https://docs.github.com/en/pull-requests/how-tos/review-pull-requests/reviewing-proposed-changes-in-a-pull-request)).
A separate repository-scoped App publisher permits the owner to supply a distinct
review. Until selected, use an explicit owner decision/manual merge; do not silently
enable a mandatory-review rule that deadlocks existing owner-authored candidates.
No protection setting or credential was changed by this review.

**F2 — High priority before unattended delivery: qualify a bounded producer.**
There is no installed/adopted native delivery lane. Owner: Herd maintainer for
adopter policy and operator for runner provision; upstream Lighthouse maintainer
for provider changes. Use the supported installer preview and exact published
package/immutable source. Adopt actual allowed paths, protected verification
inputs, independent checks, reviewer configuration, finite shared time/correction/
run budgets and explicit `merge:false`. Current provider implementation defaults
include broad paths and review disabled; those defaults are not Herd's proposed
pilot policy. Keep execution disabled until native qualification is authorized.
See installed `unattended.md`, `github-actions.md`, `execution-environments.md`,
`src/implementation.mjs` and `src/unattended.mjs` at SDLC 0.33.0.

**F3 — High priority before unattended completion: preserve manual owner merge.**
Installed `completion.md` describes an adapter that can merge after approval and
uses its integration receipt to admit final review. Owner: Herd maintainer.
`merge:false` stops unattended production at human review, but does not by itself
prove that later owner-manual merge is understood by the completion adapter.
Qualify that handoff, or use the supervised runbook. Do not fabricate the
provider's integration receipt or activate automatic integration as a shortcut.

**F4 — Medium priority, corrected in this review: remove conflicting handoffs.**
Current documents and tracker entries retained historical no-push/unpublished/
unapplied statements as current facts. Foundation tasks also depended on work
outside their proposal. Owner: Herd maintainer. Current entrypoints now link a
single dated checkpoint; owner publication authorization is consistent; unfinished
prototype/worker work is transferred to #4/#7; owner merge stays pending. Old
execution receipts remain untouched and labeled historical. Closure requires the
actual post-merge evidence described in the runbook.

**F5 — Medium priority before operating continuously: maintain evidence and
security freshness.** Owner: Herd maintainer. PR #6's zero-advisory audit is an
observation; CI uses `--no-audit` and no ongoing dependency scan is configured.
The SDK/direct packages are pinned, but no NuGet dependency locks are tracked;
profile documentation does not establish full analyzer/locked-restore adoption.
Choose risk-proportionate dependency update/audit and lock adoption separately,
with reviewed exceptions and no blanket force-upgrade. Retain source, policy,
issue intent, workflow/package/image, candidate, check and review bindings for
worker attempts. Provider artifact expiry (14/30/90 days by artifact class) and
local cleanup limits require an explicit retention/recovery decision before
continuous operation; unknown ownership/effects must be preserved for inspection.

**F6 — Medium priority for factory efficiency: reduce repeated work using observed
costs.** Owner: Herd maintainer; managed workflow changes belong upstream.
Full suites run on both branch push and PR, while foundation checks also repeat
inside the full suite and the guardrail workflow. Measure durations and failure
coverage before changing triggers. Prefer one eligible candidate suite plus main
post-merge verification and cancel superseded candidates only where cleanup is
safe. Do not remove post-merge checks or use path filtering that leaves required
checks permanently pending. No timing/cost saving is claimed by this review.

**F7 — Medium priority before automated deployment: qualify artifact promotion and recovery.**
Owner: Herd maintainer/operator. `run/build_containers.sh` builds
`herd-agent:local` and private host package directories; the Docker base is pinned
by digest, but no CI artifact publication/promotion workflow is configured.
The existing `docs/operations/aspire-containers.md` records manual restart,
health checks, preserved volumes and cutover configuration recovery. This is a
useful supervised runbook, not evidence that a tested source revision maps to an
immutable application release or that recovery was rehearsed for this candidate.
For any separately authorized release, retain checked source, resulting image ID/
digest and host-package hashes, actual configuration/migration identity, owner
promotion decision, relevant container/model/user acceptance and a tested recovery
point. Keep credentials and raw private configuration out of public evidence.
The PR-production pilot needs no deployment permission and does not wait for an
automatic release service.

## Supervised lane now and bounded unattended lane later

| Capability | Supervised now | Unattended pilot prerequisite |
| --- | --- | --- |
| Intent and decisions | Owner supplies product/scope decisions; agent prepares/refines within known authority | Authenticated, source-bound admission; unresolved product decisions stop with a durable question |
| Code and PR | Isolated worktree, scoped implementation, checks, separate review, draft PR | Explicit write policy, protected transitive verification inputs, separate credential-free check environment and trusted publisher |
| Isolation and credentials | Existing trusted interactive session; no delivery sandbox claim | Qualify exact non-root image/toolchain, private workspace/journal, no GitHub token or Docker socket in producer; audit permitted outbound/provider auth exposure |
| Independent review | Separate checkout using pinned review method | Distinct resolved producer/reviewer models and separate runs under the adopted provider contract; same-model review remains supplemental |
| Budgets and workload | Operator observes and can stop the session | Choose smaller explicit caps than provider defaults as appropriate; measure usage, refuse/flag unobserved usage according to policy; one shared host lock and capacity plan |
| Pause and recovery | Stop work and preserve uncertain state for operator inspection | Prove pause before publication, separate running-job cancellation, bounded retry only for confirmed safe failure and duplicate dispatch reuse |
| Merge and completion | Owner manual merge, exact-SHA checks, short outcome/learning | Keep `merge:false`; demonstrate manual-merge-compatible completion or retain supervised completion |
| Deployment and repair | Separately authorized bounded operation | Still excluded from the pilot; no expansion through factory readiness |

Provider limits are capabilities, not selected Herd policy: SDLC 0.33.0 defaults
to three attempts per issue/worker/24h, two consecutive failures and twenty agent
runs per repository/24h; default token ceilings are 5M implementation/1M planning.
Only reported usage is metered; without it the provider records an unobserved cap
and time remains the effective bound. Provider authentication and outbound network
access exist inside the producer; this is not a credential-free or egress-filtered
agent. Checks and the trusted publisher have different credential boundaries.

## Qualification experiment and measurement

The ordered follow-up is [#7](https://github.com/juangcarmona/herd/issues/7).
First complete one supervised owner-merged change through the runbook. Then review
supported worker installation and hosting protection as concrete, separate changes.
The first authorized unattended experiment should handle one approved, reversible,
low-risk issue and produce one draft/reviewed PR, full eligible checks and a retained
independent review, then wait for the owner. Native failure cases must demonstrate
stale/scope-change denial, duplicate reuse, budget refusal, human hold, cancellation
cleanup and interruption reconciliation. Unknown publication effects stop retries.

Retain source links and observation windows for issue-to-PR/merge time, waiting
reasons, human interventions, correction rounds, actual worker/model usage and
escaped defects. Human attention and acceptance quality were not measured in this
foundation; do not infer them from CI success, issue closure or time unattended.
Use installed `measurements.md` before building a new reporting system. Reassess
these controls after the next relevant issue; keep useful regression checks and
retire instructions or duplicate work that show no benefit.

## Limits and result

This review inspected all lifecycle stages, repository process artifacts, exact
installed provider guides and relevant control code, four initial tracker issues,
PR #6, native checks and the selected hosting settings. It is not a source-wide
security audit, a running worker qualification, a capacity/egress test, a deployed
product acceptance trial or evidence of any post-merge outcome. The optional
architecture reader's preexisting untitled diagrams remain a separate known issue.

The review changes documentation, scope handoffs and tracker accuracy. It does not
activate automation, provision a runner, change hosting protections or credentials,
merge a PR, modify a model server or deploy Herd.
