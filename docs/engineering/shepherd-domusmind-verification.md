# Shepherd DomusMind verification and remaining acceptance

Evidence date: 2026-12-13. Work is isolated on `feat/shepherd-domus-agenda` from
Herd main `c8f3f291cd9b43f3166176e3c5c396cb235d01da`. The primary checkout's
untracked attachments and the active runtime were preserved. No subagents were
launched and no retired toolkit was loaded.

## Implemented and locally verified

- Exact peer-authenticated gateway policy and connection binding; only two typed
  selected-child reads, fixed HTTPS MCP endpoints and no model-selected identity.
- Private token bindings, expiry, refresh rotation, scope rejection, TLS validation,
  selected-member projection and metadata-only receipts. Old reads cannot replay
  family content after revocation.
- Private PKCE preparation/exchange with exact reviewed actor/policy, resource,
  redirect, one-use state, S256 and adult-exported selected-child grant receipt.
  The helper has no human-password fallback or runtime activation operation.
- Nineteen isolated HTTPS MCP/OAuth/gateway tests, including a real isolated
  AgentHost/MAF journey with fake inference; nine private enrollment boundary tests.
  Fixtures test denied writes, cross-household/member scope, expired/revoked access,
  rotation, TLS rejection, redirects, malformed/oversized results, missing timezone
  authority, privacy of persisted data and successful empty versus failure results.
- The initial complete `./run/check.sh` passed at implementation `5a205f9`: 156 compatibility checks, 120 platform assertions,
  72 collaboration assertions, 56 collector tests, 124 other Python tests and
  the 18-skill/70-file pinned catalog. Product validation has zero errors and 16
  existing warnings. The tightened HTTP-revocation assertion also passed separately. After self-review, all 28 connector/enrollment tests passed again with Git-storage rejection and all-day end-date regressions.
- NuGet reported no known vulnerable packages in the Core dependency graph at the
  time of this check. This is a bounded dependency assessment, not proof of absence.

The fixture's household zone is an explicitly synthetic preference. It does not
establish a real household timezone decision. No actual household name, event,
credential, raw prompt or delegated token enters this evidence.

## Self-review fixes and preventive evidence

Self-review found two consequential gaps in the initial candidate: private file
permissions alone did not prevent tokens being placed under Git, and an all-day
end date could be included in the following day. The connector and enrollment
helper now reject Git ancestors, enrollment is restricted to its dedicated token
file, and all-day event end dates are exclusive. Three focused regressions join
the existing fail-closed repository gate. This is self-review and does not replace
independent approval. Final CI and image receipts must bind the corrected head.

## Review, merge and actual deployment

The coordinator reviewed PR #22 at exact head
`6da2811f9cfd7fb1df292d0c560225f6a9abb455` in a separate clean checkout.
That was coordinator review; a separate checkout did not make it independent.
No blocking source finding was established; all 28 focused tests passed after
building the required binaries and runtime skill catalog. The squash merge
`87a8ac0f8158cbc31696d5764c8edd90becd0bf1` has the same source tree.
[Exact-merge native CI](https://github.com/juangcarmona/herd/actions/runs/49160544028)
passed. This review does not cover the subsequent corrective branch.

The observed live deployment initially remained at `c8f3f291`, verified through
assembly metadata and all six running immutable container image IDs. The effective
unit selects `runtime-main-c8f3f291.json`, not the historical `runtime.json`.
The deployment revision is recorded in private revision-bound receipts and the
[single coordinated ledger](https://github.com/juangcarmona/domusmind/pull/390).
The reviewed merged revision is now deployed locally from
`/home/juan/worktrees/herd-main-87a8ac0-deploy`, with immutable agent image
`sha256:a6579cfa9141f007b9bae03f9324e2e59f79d9fceacc8e7ed92bec443f5fbb5b`
and gateway DLL SHA-256
`2a2ab0ec04cd519093a64baf7caa61e1f66984b33d06b250e1adb1dfb3ee490d`.
Actual gateway assembly metadata contains the full merge SHA; all six running
containers use that image. Six temporary containers separately passed fake-MAF,
identity, network-denial, native-skill and restart qualification with zero GPU
requests. All six live readiness endpoints and the operator console recovered.
The inference service PID remained unchanged. The live configuration has no
DomusMind grant/connection and collaboration was not activated.

No merged PR or checkout path proves that a live grant works.

## Approved narrow contract; corrective implementation pending review

On 2026-12-13 the owner approved and authorized native application of the narrow
contracts in both repositories, the limited in-process OAuth pilot and official
household zone Europe/Madrid. The native CLI applied Herd's two artifacts without
a citation conflict. DomusMind's broader MCP/write roadmap remains unapproved.
Adult consent and selected children have not been supplied by this chat decision.

The follow-up adds a five-minute, one-use private TLS callback. The adult signs
into DomusMind and selects children in its UI. A new source-owned bearer endpoint
returns only the current named grant and official household timezone, replacing
manual family-ID and browser-export transfer. The helper validates this receipt,
stores bound private credentials and stages a candidate configuration; it cannot
activate a runtime. It refuses to overwrite an existing delegated connection.

Each gateway read now checks the actual DomusMind timezone/authority against the
configured household binding. An absent or changed authority stops the read before
agenda retrieval. This fails closed until an operator reconciles a changed zone.
Six callback tests include a real local HTTPS receiver using owned fixture data,
normal certificate/IP verification, wrong-state denial and one-use code handling.
They do not certify the actual callback, consent or revocation.

These corrective commits were authored by the coordinator. Their self-review,
local checks and CI are separate from the independent review required to merge.
No review agent was launched, as requested by the owner.

## Remaining live acceptance

The actual Node Home service was beta.3, wildcard HTTP, with no registered Herd
client or OAuth certificate mounts at initial inspection. Private TLS/key/config
material has been staged and validated but not promoted. Actual TLS, private
reachability, certificate persistence after restart, exact registered metadata,
the configured household field and adult-selected consent still need evidence.
Keep HouseholdWrites disabled. The runbook's real read and actual adult revocation
remain required; fixture success never satisfies them. Issue #387 stays open.


## Corrective branch verification

The complete fail-closed repository gate passed after the source changes, with
156 compatibility checks, 120 platform assertions, 72 collaboration assertions,
56 collector tests, 134 other Python tests and the pinned 18-skill/70-file catalog.
The focused connector/enrollment/callback set contains 35 tests. The callback's
owned HTTPS fixture verifies normal trust/IP validation, invalid-state rejection
and one-use consumption. A fixture cleanup warning was corrected and its affected
callback tests rerun. Product/architecture checks and independent review remain
revision-bound; no live consent/read/revocation is claimed.


## Retrospective independent review on 2026-12-16

The owner authorized one independent reviewer for Herd PR #22 and DomusMind
PR #390. Agent `review_shepherd_domus_merge` reviewed Herd's exact
`6da2811f9cfd7fb1df292d0c560225f6a9abb455` against
`c8f3f291cd9b43f3166176e3c5c396cb235d01da`. Its complete `./run/check.sh`
passed, but an additional gateway fixture exposed a midnight DST boundary defect
in `America/Santiago` on 2026-09-06. The reviewer requested changes. It also reproduced an interoperability defect:
DomusMind native all-day ranges retained an inclusive end while Herd expects an
exclusive end. The owning DomusMind correction normalizes those native ranges;
Herd retains the imported-event exclusive contract. This
post-merge review does not satisfy the missing historical pre-merge review gate.

The follow-up resolves calendar boundaries to their first existing instant and
uses the earlier instant when midnight repeats. Regression fixtures cover a gap
at either end of the day, both occurrences of a repeated midnight, and a valid
day whose end crosses a skipped calendar date. A missing requested date remains
a failure. They remain
synthetic evidence; current-head checks and the same reviewer's follow-up are
required before this correction merges. The regression belongs to the normal
runtime suite so the complete gate exercises midnight transitions in future work.
No source deployment, provider consent, agenda read or revocation is established
by these checks. The recorded active Herd revision remains
`ace38752ae9d0895206370554c0a9707e7a6a6f7`; HouseholdWrites stays disabled.
