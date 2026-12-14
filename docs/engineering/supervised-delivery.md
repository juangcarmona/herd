# Supervised delivery and completion

This is Herd's current operator handoff, under [AGENTS.md](../../AGENTS.md) and
the installed Lighthouse lifecycle. It fills the manual-merge completion gap;
it does not replace ProductShape, ArcShape, OpenSpec or native worker receipts.
See [the factory review](software-factory-review.md) and [follow-up #7](https://github.com/juangcarmona/herd/issues/7).

## Start a bounded issue

Confirm the repository and current source, work item, intended outcome, applicable
accepted product contracts and unresolved decisions. Separate an authorized action
from missing product meaning: do not ask again for commits, branch pushes or PRs,
and do not invent approval of a new product delta. Follow the owner's current
restrictions on agent delegation. Keep dirty work safe with an isolated worktree.
Record assumptions and scope on the issue or its
linked specification; a chat is not the only handoff for a long-running item.

Product behavior changes follow the approved ProductShape delta and current
genuine citations. Architecture decisions stay in ArcShape. Delivery tasks stay
in OpenSpec. Local engineering/doc corrections do not require a fictitious Product
Change. Use the relevant pinned methods and risk-proportionate checks.

## Produce and review the candidate

Implement one coherent increment. Run `./run/check.sh` and any changed-behavior
acceptance checks; runtime-only success cannot waive product or security checks.
For meaningful changes use the pinned `review-pr` method, resolve substantiated
findings and recheck affected conclusions after source changes. Obtain independent
review when the owner requires it for the task or repository hosting controls
require it. Retain the checked revision, review type, commands/results and material
unverified outcomes. Do not describe self-review as independent review.

Commit, push and open a pull request ready for review. Use a draft only for an
explicitly identified early delivery-spec review, then mark it ready when that
preparation is complete. Link the issue, scope, source/head and relevant
product/specification decisions. Keep existing PRs and feedback together instead
of opening duplicate implementations. Confirm eligible hosted CI on the current
head. Use the pinned `write-like-human` skill for the PR title and description.
Explain the problem, resulting behavior and relevant validation for a reviewer
who has not read the conversation. Make the actual user journey visible where
behavior changes; passing tests and an older screenshot do not establish current
operator acceptance.

## Review and authorized integration

Retain the PR, review disposition, current native check links and
remaining risks. On 2026-12-11 the owner authorized working through the backlog
and explicitly delegated PR merging. For this backlog the coordinating agent may
merge after eligible checks pass on the current head and any review explicitly
required by the owner for the task or by repository hosting controls is complete.
Recheck the target repository, default branch, scope, head and hosting controls
immediately before integration. Stop uncertain publication effects for inspection.

This authorization does not create a native GitHub owner-approval event. A worker
whose installed contract requires such an event must retain that prerequisite;
do not forge its receipt or silently weaken the provider. Keep unattended pilot
merge policy false until the chosen integration path is actually qualified.

## Observe integration and complete the issue

After an authorized merge, confirm through GitHub the PR's actual `merge_commit_sha`
and base/default branch. Observe native post-merge CI for that exact SHA and its
actual workflow/event. If another change advances main, do not report the newer
run as verification of the earlier merge. Missing, skipped, pending and failed
checks remain distinct. A green pre-merge head is not post-merge evidence.

Record the PR and merge SHA, exact-SHA run links/results, applicable acceptance,
review disposition, outstanding follow-ups and one useful learning or a reasoned
no-change disposition in the existing issue/PR and linked evidence. These records
are supervised observations; do not label them authenticated Lighthouse worker
integration or delivery-acceptance receipts.

Close the issue and archive the completed delivery specification through the
installed OpenSpec route only when its own acceptance is satisfied. Keep any
required archive/source update reviewable in a follow-up PR when necessary; use the same reviewed integration path for evidence updates. Transfer unfinished out-of-scope work
to linked items without marking it done. If merge-SHA CI or acceptance fails,
retain the open completion problem and prepare a bounded correction PR; do not
retry uncertain publication, mutate production or automatically revert main.

Merge does not establish deployment, model qualification, real infrastructure
change or operator acceptance. Those steps retain their own authorization and
revision-bound evidence.

## Separately authorized release or deployment

When the owner requests a release, bind the checked source to actual application
image IDs/digests and host-package hashes. Use the existing container deployment
runbook for owned state, restart and recovery, preserving the prior tested release
and migration/restore point. Record the owner's promotion decision and actual
container, model or operator acceptance required by that release. A mutable local
image tag or a green source build alone is insufficient release identity. Do not
publish private configuration or credentials in the receipt. This handoff grants
no deployment or model-operation permission.

## Current checkpoint: foundation and investigation integrated

Observed 2026-12-11: the owner merged foundation PR #6 into main as
`c2b58ba3ab178b7ba21dc5c06836da9c221beaee`. The later process/contract and
Hawk–Spider implementation reached main through PR #9 as
`924db49af1b7ecda2d4bb0e95e88bc725fd59def`; PR #10 first merged into #9's branch.
Both exact merge SHAs have successful native push runs for Herd and Lighthouse
guardrails. The latter Herd run includes the synthetic process/browser journey.

[The completion receipt](delivery-completion.md) records the source/branch lineage,
check links, independent reviews, bounded owner acceptance, native OpenSpec
archives and the concrete archive-validation learning. Foundation #3 can close;
investigation #4 is already closed by integration. This source acceptance does
not establish a witnessed live operator session, collaborative deployment or
real-model qualification. The feature remains opt-in without live grants.

Factory qualification stays in [#7](https://github.com/juangcarmona/herd/issues/7).
The broader collaborative Product Change remains draft. These completion records
are supervised observations rather than authenticated worker receipts. Refresh
this dated checkpoint from GitHub before acting on it.
