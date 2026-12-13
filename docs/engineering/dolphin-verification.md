# Dolphin supervised delivery verification

Evidence recorded on 2026-12-13. Implementation revision:
`d2d64d5a81e4d3dd804c9afedd172c97065852a5`, based on Cricket
`2f32e88002bbbe2cb7442f748c8cc4277ca5bb8b`. Later documentation commits do not
change that implementation. The owner selected the mission, channel and existing
bot, added posting permission, then explicitly requested implementation. This
covers the first supervised edition, not unattended publication activation.

## Local verification and independent review

The complete `./run/check.sh` gate passed: foundation, factory admission controls,
ProductShape, citation consumers, ArcShape, strict OpenSpec, source secret scan
and runtime suites. Runtime evidence includes 156 compatibility checks, 99 platform
assertions, 72 collaboration assertions, 56 collector tests and 95 other Python
tests. Product validation retained 16 existing warnings and no errors. All 60
OpenSpec citations were current. The focused Dolphin suite contains 15 tests.

The separate detached checkout used the pinned `review-pr` method through final
implementation `d2d64d5`. One material finding was reproduced: stale unpublished
drafts could reserve recent source IDs forever. The fix expires only draft
reservations after 48 hours and creates a new edition identity on fresh research.
A regression verifies identical model output can form a fresh edition while the
expired edition cannot send. Sending and uncertain reservations remain held.
The reviewer also corrected the optional six-agent UI qualification count. Final
review found no outstanding issues; review does not supply editorial acceptance.

The first integration run exposed a test assertion which incorrectly treated normal
`inference` and `run` audit events as unrelated capability execution. The corrected
assertion still rejects every unrelated executed capability, while the isolated
fake-model test proves an actual `ai.news.read` adapter execution.

## Containers and local activation

The native code and manifests have not changed since `97a4545`. The versioned image
`herd-agent:dolphin-97a4545` has ID
`sha256:ff48f2673e9c07066237ceb9547f863aa22caaf92299172507f81fa99fad8697`.
Six temporary containers passed fake-inference qualification, including Dolphin's
scoped news read, a separate zero-grant animal, distinct kernel identities,
unknown-UID denial, forged-identity rejection, denied direct TCP/UDP/Docker access,
read-only roots, restart persistence and shared inference peak one. No real GPU
requests occurred in that qualification. The optional UI combination was corrected
but was not rendered in this run; no interface code changed.

A separate private candidate runtime configuration and service override retain a
rollback copy and preserve the original configuration. Activation occurred with all
five prior agents and shared admission idle. All six readiness endpoints recovered.
Dolphin uses UID 62101, port 17646 and only
`ai.news.read / bastion / ai-news`. Existing peer policy and inference profile were
compared unchanged; no inference service or model configuration was modified.
Cricket's research and notification timers remained active and its retained
opportunities were preserved. Private configuration, credentials, collected source
bodies and model responses remain outside source control.

## First research and channel publication

All seven configured feeds were read successfully. arXiv supplied no recent batch
entries in this retrieval; this is not evidence that no relevant papers exist.
The title-only Hugging Face feed required a bounded read of the original article
body. The collected evidence included that article and recent SDK release notes.
The first real Dolphin assessment completed two model calls, 5,433 actual tokens
and one authorized snapshot read. It retained three source-linked Spanish entries.
Titles and summaries were checked against the exact collected publisher excerpts
before explicit publication.

The publisher rechecked the existing bot, exact numeric channel identity and current
posting permission. Telegram accepted one edition in `@dolphinnewsletter`, returned
message ID 2, and the local edition/source receipts were persisted as published.
This establishes API acceptance, not receipt on the owner's phone or approval of
the editorial format. No second message or automatic publishing timer was enabled.

## Pending acceptance and limits

The owner still needs to review the first edition and choose the publication hour.
The intended cadence is every two days; unattended activation remains pending.
Coverage is seven fixed publisher feeds with bounded article supplementation,
not universal browsing or an exhaustive ranking of AI developments. Normal source
and model uncertainty, draft expiration, ambiguous-send reconciliation and rollback
are documented in [the Dolphin runbook](../operations/dolphin.md).

Historical memory and the main checkout initially described Telegram as incomplete,
while the active Cricket worktree and live timers proved it was already working.
For this mission the reusable correction was to inspect active worktrees, private
configuration presence and current delivery receipts before proposing a new bot.
No duplicate credential or replacement Cricket destination was created.
