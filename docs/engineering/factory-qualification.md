# Native factory adoption and qualification

As of 2026-12-11, exact Lighthouse SDLC 0.33.0 workflows are installed. The lane
is staged as enabled, with native merging disabled; actual worker admission is
not yet qualified. Deterministic preparation used zero provider calls and
preserved the shared operator pause.

## Pilot admission update — 2026-12-11

The owner clarified that “no budget today” meant no spending limit, authorizing
continued real-pilot qualification. This supersedes the earlier zero-paid-use
interpretation.
PR #12 merged at `54b2fad81abd198fa0e7b8dd0d0d00f329e59f63`; both exact-main
workflows passed, including the process/browser journey under protected integration.

The lane policy is now staged as enabled, with native merge still false. Actual
worker dispatch remains gated by repository activation, private runner admission
and exact-run operator authority. The publisher needs Actions PR creation with
read-only default permissions; GitHub combines that setting with approval
permission. The native profile records this explicit exception, while requiring
approval for **all external fork contributors** before their workflows can run.
No external PR is admitted merely because its author contributed before.

The [Herd-only admission hook](../../deploy/factory/herd-pilot-admission.mjs)
uses a shell entry point, as required by GitHub runner job hooks, and provides a
one-run exception on the new Herd runner. It requires the exact owner,
repository ID, manual native unattended workflow on main, job, first attempt,
run ID, source SHA and an operator-owned mode-0600 permit expiring within one hour.
Every other request delegates to the existing shared hook, which retains the
Bastion pause. Existing runners and hooks are unchanged. The producer receives
neither the permit nor Docker access. Remove the permit after the run. A staged
hook is not evidence that the runner, model access or pilot has succeeded.


## What is prepared

The supported installer was previewed and applied:

```bash
node node_modules/@juangcarmona/lighthouse-sdlc/src/install-workflows.mjs . package --with-unattended --apply
```

The installer and gh-aw 0.93.2 own all generated locks. No lock was hand-edited.
CLI 0.15.1 and SDLC 0.33.0 registry tarballs/integrities match the repository lock;
both declare source `3521281334a4041270d7db3986373a2c3402fe24` and Apache-2.0.
Updating a package does not update installed workflows or prove execution.

The adopter policy permits one reversible documentation pilot, limited to
`docs/operations/investigations.md`, with one correction and a twenty-minute
absolute route allowance. Hotfix and native merging are excluded. Both
implementation and independent checks run the complete `./run/check.sh` after a
clean installation in one command; independent commands do not share scratch
state. Verification scripts, tests, manifests, locks, workflow/harness policy,
product/architecture authorities and canonical specifications are protected.
No verification corrections are admitted.

The project declares Sol medium for implementation and Luna high for independent
review. Those identifiers and efforts exist in the operator capability metadata;
this is not evidence that the provider accepts them. Native admission also checks
the actual resolved model IDs and separate run IDs. Same-model separate agents
remain supplemental review.

`npm run verify:factory` uses the installed provider validators and exercises its
disabled-policy rejection without starting an engine. The complete repository
gate now includes this check. Repository execution variables remain unset and the
unattended policy is staged as `enabled:true`, `merge:false`.

## Deterministic host qualification

The operator's previously configured dotnet image was missing. A different
existing artifact was explicitly selected and qualified as a new base, not
silently treated as that missing image:

- Base: `sha256:820fdb3a8136e17b4f8f17ac46f60592d5ba8328457b3987b1f10884c4c9bc70`.
- Herd image: `sha256:30f774dc8bbf10e822d1bd92741e6ed61c77c200e2fadea9a0397fbd63d2d1d1`.
- Native preflight: Node 24, OpenCode 2.1.0, Git, Chromium, .NET SDK 10.0.115
  and complete Aspire 13.6.5 CLI/bundle passed under UID 20003, read-only root,
  no source/authentication mounts and no network.

The base lacked Python. The [operator build recipe](../../deploy/factory/Dockerfile)
adds it without changing existing images or runtime configuration. This recipe
requires the selected local immutable base; it does not claim a published image
or a portable registry release. The resulting image passed the provider preflight
with an explicit Python executable check.

The installed `runImplementationChecks` then ran a credential-free deterministic
check against source `e4b289995019ea1968f28e2eb8f003a69b3cba59`, whose tree was
integrated by PR #11. It executed clean npm installation and the full repository
gate: 306 .NET assertions, 88 Python tests, skills integrity, current citations and
strict architecture/specification validation. Exit status was zero and native
service cleanup returned true. The provider created only its source, harness and
diagnostics mounts; no provider-auth volume, GitHub token or Docker socket was
provided. This is native check-container qualification, not an authenticated
workflow execution, real worker pilot or publication receipt.

The existing operator job-start hook was also tested with the Herd unattended
workflow identity while the shared pause was present. It rejected admission with
exit 1 before the unattended early-return and emitted
`Bastion agent admission is paused by the operator`. The marker's inode, timestamp
and size remained unchanged. No shared runner was repurposed or reconfigured.

## Hosting protection and publisher boundary

The declared GitHub profile requires a PR, current `verify` checks from GitHub
Actions App 15368, resolved review threads and no force-push/deletion bypass on
main. The evidence branch has separate deletion/non-fast-forward protection.
On 2026-12-11 the native profile adapter applied only those two rulesets to
verified repository ID 1491140602. Its final readback returned `passed`, with
no bypass actors. Unrelated repository settings were preserved. This establishes
installed rules and readback. A temporary qualification branch with an exact copy
of main rules rejected an unchecked direct update, a force rewind and deletion
(HTTP 422 each); the branch and temporary ruleset were then removed. Main was
not mutated by these probes. A subsequent protected merge remains separate evidence. The evidence branch is reserved and has no published
receipts yet.

Formal GitHub review count is zero because current PRs use the owner's account,
which cannot approve its own PR, and the owner explicitly delegated merging.
Independent adversarial review remains required by Herd's contributor contract;
zero formal reviews is not evidence that GitHub enforces that independent review.
The native completion adapter's separate owner-approval requirement is unchanged;
chat authorization cannot forge its approval event.

The current Actions publisher setting still denies bot PR creation. Before a
real pilot, select the supported hosted publisher path and qualify eligible CI:
either explicit maintainer approval for held bot-created workflow runs or a
repository-scoped verification App. App registration/key issuance has not been
performed, and no credentials were copied into source. Keep publication,
credential-free validation and the authenticated producer as separate boundaries.

## Remaining issue #7 acceptance

The supervised lane has completed exact-SHA checks and native specification
archives through PR #11. The unpaid preparation above does not complete the
unattended acceptance experiment. Remaining work is:

- Provision a Herd-scoped runner using the existing pause hook and shared lock;
  preserve other repositories' identities and configuration.
- Admit a new bounded budget and explicitly qualify actual provider access.
- Qualify the trusted publisher and eligible current-head CI, then run one real
  owner-admitted low-risk issue through distinct producer/reviewer executions.
- Prove duplicate reuse, stale scope denial, cancellation, budget stop and
  interrupted publication recovery with native workflow receipts and cleanup.
- Retain measured usage, interventions and outcome; keep unavailable billing and
  provider data explicit. Merge through the authorized reviewed path and observe
  the exact resulting main revision.

Do not label these remaining items complete from generated files, preflight or a
synthetic result. No production deployment, inference-server modification or
infrastructure repair is part of this adoption.

## Candidate CI efficiency

Herd's owned full workflow now runs for every PR and every main push, plus the
native immutable verification-ref prefix. It no longer repeats the same full
suite merely because a normal feature branch was pushed before its PR.
Superseded PR runs can cancel each other; main runs use unique concurrency groups
and remain independently observable for exact merge-SHA completion. This changes
triggers, not required checks or the full gate. No cost saving is inferred before
observing the new run durations. Managed Lighthouse guardrail sources are untouched.
