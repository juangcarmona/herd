# Conditional maintenance source review

The implementation has no remaining blocking findings within the examined scope
at source revision `799e9d99bb60665369f6de42c5c2cb0789ef9d17`. This is a local independent code review,
not owner approval, CI acceptance, deployment or evidence of real cleanup.
The complete repository gate was still running when this record was written.

## Revision and review boundary

- Repository: `juangcarmona/herd`, numeric ID `1491140602`.
- Base: `f22fa1224c65b19a57f920e94ce673fe2d436210`.
- Reviewed source: `799e9d99bb60665369f6de42c5c2cb0789ef9d17`.
- Methods: pinned `review-pr` and `review-code-security`, including the .NET
  profile and evidence guidance. No retired toolkit content was loaded.
- Review type: a separate agent reviewed implementation written by the coordinator
  and another implementation agent. This reviewer authored the product, ADR and
  runbook text; review of that documentation is self-review and structural
  verification, not independent review.

The review traced the local monitor, durable scheduler/outbox, Castor manifest,
native AgentHost endpoint, model-tool and background-worker callers, gateway
policy/ledger path, fixed maintenance adapter, private-policy helper, process
reference observer and focused tests. It included untracked files during
implementation and confirmed that both Castor source files are tracked in the
reviewed revision. No production credentials, model requests, Telegram messages,
cleanup or runtime activation were used by this reviewer.

## Findings and disposition

| Finding | Evidence and consequence | Correction confirmed in reviewed source |
|---|---|---|
| High: maintenance operations exposed through the generic model read tool | The original generic capability filter admitted the new mutating capability identifiers. Normal chat or worker execution could select them. | Exclude maintenance from model-visible tools; native-only agents reject chat/CLI model entrypoints and do not start pack/collaboration workers. Focused tests cover mixed manifests and independent grants. |
| Medium: incident threshold flapping bypassed model cooldown | Synthetic inode percentages alternating around the critical threshold caused assessments at 0, 120 and 240 seconds despite a 1,800-second cooldown. Recovery also discarded suppression history. | Retain bounded recent-attempt history across severity and recovery transitions, defer analysis until cooldown and preserve explicit deferred state. |
| Medium: a full notification queue dropped pending or uncertain notices | A synthetic tick with sixteen unresolved notices removed the oldest notice through list slicing; the subsequent capacity check could not fire. | Preserve all nonterminal notices, stop new external effects at capacity and drain/reconcile notices before admitting another cycle. |
| Medium: acknowledged effects could lose their notification on interruption | Cleanup flags were persisted before the corresponding cycle/receipt entered durable monitor state. A crash in that window could leave no follow-up event. | Reserve a building notice and shared durable cycle before external requests. Persist actual receipts with state transitions; reconstruct an explicit interrupted notice at startup without replaying cleanup. |
| Medium: legitimate null cleanup results stopped monitoring | The actual wire result contains `cleanup: null` when a plan does not admit cleanup. Notification rendering dereferenced it and failed again during restart recovery. Reproduced with a synthetic wire result. | Handle null cleanup explicitly; a wire-shaped fixture verifies both ordinary notification and interrupted-cycle recovery. |
| Product scope: symlink leaves were admitted despite the approved exclusion | The initial helper intentionally unlinked symlink leaves without following them, while the applied cleanup rule excludes symlinks. | Preserve the approved rule: reject candidate trees containing symlink leaves, as well as symlinked ancestors; keep external targets untouched. |
| Delivery: Castor definitions were missing from the first source commit | The working tree supplied untracked Castor files to tests, but the committed tree omitted them. | Both `agents/castor/agent.json` and `instructions.md` are tracked in the reviewed revision. |

The observer has a process-local wall-clock alarm as well as the helper's subprocess
timeout, so its normal lifetime does not depend solely on the Docker client.
The fixed trusted observer alone has host PID visibility, `SYS_PTRACE`,
`DAC_OVERRIDE` and an AppArmor exception. It has no network or host bind mounts,
a read-only root, an immutable operator-selected image and bounded metadata reads.
Its output contains only use/completeness counters. These privileges are not
assigned to Castor or exposed as agent-selected commands or paths.

## Verification evidence

The independent reviewer executed these non-production checks after the relevant
fixes: 22 scheduler/cleaner tests, 15 monitor tests and 10 process-observer tests,
all passing. Fixtures use synthetic counters and temporary generated caches;
they do not establish production eligibility or unrestricted process visibility.
The reviewer also checked current ProductShape/OpenSpec citations: 41 documents,
199 current citations, zero stale/tampered/unresolved citations. Strict OpenSpec
validation, ArcShape's twelve sections and 37 architecture citations, pinned
skills and whitespace validation passed. Fourteen existing product warnings
remain; they were not waived.

The implementation coordinator separately reported 35 C# maintenance assertions,
four real process/native-endpoint fixtures and four existing citation-provider
regression tests passing. Those executions are implementer evidence rather than
checks independently executed by this reviewer. The endpoint fixtures exercise
kernel peer authentication, one bounded run, denied grants, invalid arguments,
closed-run replay refusal and zero model calls. The complete repository gate and
native CI require their own exact-revision result before merge acceptance.

The complete-gate preparation exposed two tooling conditions. Large JSON output
from the pinned ProductShape provider was truncated when captured through a pipe;
regular-file capture preserves the complete report while retaining fail-closed
schema, count, document and citation checks. A later existing collaboration fixture
hit the runtime's 100-character Unix-socket path bound under an overly long task
temporary directory. The coordinator selected a shorter private task TMPDIR;
the runtime limit and required checks remain unchanged. Neither condition is
reported here as a passing full gate.

## Qualification limits and next state

Initial policy must still be backed by a current inventory of exact private,
operator-owned expired generated cache roots and actual independent grants.
Reference inspection is a bounded snapshot; it cannot prove that a new process
will never begin using a file afterward. Scope and retention remain private
operator authority. The isolated agent receives no policy credentials, shell,
Docker access or model-selected cleanup target.

The source permits a completed bounded pass with remaining pressure and retains
partial or uncertain outcomes without blind replay. A Telegram API receipt proves
acceptance, not phone receipt. Runtime restart, installed timer cadence, real Suri
analysis, actual cleanup effects and Telegram delivery remain unverified in this
source review and require a separate deployment receipt. No model-server change,
broader repair, Docker pruning, worktree deletion or household write is approved
by this review.

## Castor conversation follow-up (2026-12-17, implementer review)

The deployed `e2674823b218b1dce55e0adcba861d817d35dad2` accepted a pack
message addressed to Castor, but both service startup and the worker itself skipped
conversation processing for maintenance-only definitions. The retained turn had no
claim or execution attempt. The operator subsequently selected conversation support
with cleanup remaining deterministic. The reported live turn was observed cancelled;
this follow-up does not resubmit it.

The service now starts Castor's pack worker. Its existing tool projection excludes
both maintenance capabilities, and the Castor definition grants no source reads or
specialist consultation. The deterministic endpoint, independent policy, admission,
per-agent lock and CLI/scheduler restrictions remain in place. Instructions require
explicitly unknown machine facts instead of invented hardware evidence. The advisory
input/output and hourly budgets are documented in the runbook; total work is still
bounded and maintenance shares those limits with conversation.

The implementer used the pinned `write-maintainable-code` and `review-pr` methods
to trace service startup, tool construction, native execution and the shared lock.
This follow-up is self-review, distinct from the independent review above. Its exact
revision and hosted checks are bound in the accompanying PR.

A new case in the existing endpoint fixture failed on the original worker with
`completed != queued`. It passed after the correction: one synthetic model request,
no model tools, no maintenance helper effects during conversation, then a completed
native plan/cleanup with no additional inference. All five endpoint cases passed.
No real cleanup, household request or GPU call was used for this qualification.
The complete gate is recorded separately for the final candidate.

The existing unit case assumed that a maintenance-only pack worker returned
without checking pack status. With conversation support that assumption caused
an indefinite retry against its unconfigured HTTP client. It now supplies an owned
disabled-pack response and asserts that only `GET /pack/status` occurs. Model-tool
exclusion, denied maintenance calls and the investigation-worker restriction remain
asserted; the endpoint case separately exercises enabled conversation processing.

Local verification initially encountered a full root filesystem. Only this task's
generated dependencies were removed; matching installed dependencies were reused,
and build outputs were staged on private temporary storage. A missing relative
collector link in the staged compatibility layout was corrected before rerunning.
These setup failures are not source-verification successes. Production replacement,
live inference qualification and any new hardware-inspection permission remain
separate decisions.
