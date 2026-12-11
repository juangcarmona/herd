# Supervised delivery and completion

This is Herd's current operator handoff, under [AGENTS.md](../../AGENTS.md) and
the installed Lighthouse lifecycle. It fills the manual-merge completion gap;
it does not replace ProductShape, ArcShape, OpenSpec or native worker receipts.
See [the factory review](software-factory-review.md) and [follow-up #7](https://github.com/juangcarmona/herd/issues/7).

## Start a bounded issue

Confirm the repository and current source, work item, intended outcome, applicable
accepted product contracts and unresolved decisions. Separate an authorized action
from missing product meaning: do not ask again for commits, branch pushes, PRs or
review agents, and do not invent approval of a new product delta. Keep dirty work
safe with an isolated worktree. Record assumptions and scope on the issue or its
linked specification; a chat is not the only handoff for a long-running item.

Product behavior changes follow the approved ProductShape delta and current
genuine citations. Architecture decisions stay in ArcShape. Delivery tasks stay
in OpenSpec. Local engineering/doc corrections do not require a fictitious Product
Change. Use the relevant pinned methods and risk-proportionate checks.

## Produce and review the candidate

Implement one coherent increment. Run `./run/check.sh` and any changed-behavior
acceptance checks; runtime-only success cannot waive product or security checks.
For meaningful changes obtain a separate-checkout adversarial review, resolve
substantiated findings and recheck affected conclusions after source changes.
Retain the checked revision, commands/results and material unverified outcomes.

Commit, push and open a pull request ready for review. Use a draft only for an
explicitly identified early delivery-spec review, then mark it ready when that
preparation is complete. Link the issue, scope, source/head and relevant
product/specification decisions. Keep existing PRs and feedback together instead
of opening duplicate implementations. Confirm eligible hosted CI on the current
head. Make the actual user journey visible where behavior changes; passing tests
and an older screenshot do not establish current operator acceptance.

## Handoff to the owner

Give the owner the PR, independent review disposition, current native check links,
remaining risks and any product/operational decisions. The owner approves and
performs the merge. No agent or installed completion adapter receives merge
permission from this runbook. Current owner-authored PRs cannot obtain a distinct
self-approval on GitHub; preserve an explicit owner decision/manual merge while
separate publisher identity and review protections are being designed in #7.

## Observe integration and complete the issue

After the owner merges, confirm through GitHub the PR's actual `merge_commit_sha`
and base/default branch. Observe native post-merge CI for that exact SHA and its
actual workflow/event. If another change advances main, do not report the newer
run as verification of the earlier merge. Missing, skipped, pending and failed
checks remain distinct. A green pre-merge head is not post-merge evidence.

Record the PR and merge SHA, exact-SHA run links/results, applicable acceptance,
independent review, outstanding follow-ups and one useful learning or a reasoned
no-change disposition in the existing issue/PR and linked evidence. These records
are supervised observations; do not label them authenticated Lighthouse worker
integration or delivery-acceptance receipts.

Close the issue and archive the completed delivery specification through the
installed OpenSpec route only when its own acceptance is satisfied. Keep any
required archive/source update reviewable in a follow-up PR when necessary; do
not bypass owner merge to tidy evidence. Transfer unfinished out-of-scope work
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

## Current checkpoint: foundation

As observed 2026-12-10, [PR #6](https://github.com/juangcarmona/herd/pull/6) at
`4e206ac17cd7e0d00724c8b5a8bd7a51c2f3649c` was published and subsequently owner-merged to main as
`c2b58ba3ab178b7ba21dc5c06836da9c221beaee`.
CHG-INITIAL's forty artifacts are owner-approved and applied on the candidate;
35 broader future artifacts remain draft. Independent review closed all three
findings; the final two-line diagram change was checked separately. Native
[full verification](https://github.com/juangcarmona/herd/actions/runs/48574610373)
and [guardrails](https://github.com/juangcarmona/herd/actions/runs/48574610335)
passed. The suite executed 234 .NET assertions and 88 Python tests. Owner merge is observed separately from the pre-merge checks above. No
post-merge verification, deployment or new collaborative runtime is inferred.

Next foundation action: verify exact merge-SHA CI and complete the handoff above.
PR #8 was owner-merged into the foundation feature branch, not main; PR #9 carries
those reviewed process changes forward to main alongside the narrow proposal.
Prototype product/delivery elaboration stays in [#4](https://github.com/juangcarmona/herd/issues/4);
worker qualification stays in #7. The foundation is not held open until those
later increments are implemented. Refresh this checkpoint from GitHub when acting
on it; a dated observation is not permanent current state.
