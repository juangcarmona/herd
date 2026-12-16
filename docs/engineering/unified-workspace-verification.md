# Unified workspace verification

The 2026-12-16 owner request unifies Herd's interface around conversations with
Owl. Agents, retained requests and settings share its navigation and appearance.
The implementation uses English UI text and preserves existing stored content.

## Reviewed source

- Repository: `juangcarmona/herd` (`1491140602`).
- Base: `edb5b472476c4e499c5ed3b997159a14d226caac`.
- Implementation: `e39467aeb739b58265d6349c14cf54ca7a8df1c7`.
- Reviewed qualifier follow-up: `333aa482bdf034009e5da1fa3cc551b7176aa921`.
  This changes route/text assertions only; application source is identical.
- Review: self-review by the implementing Codex agent using the pinned
  `review-pr` method. This is not independent review or owner acceptance.

The review covered the shared shell, route restoration, mounted editor/history,
conversation drafts and pending requests, operator telemetry projection, legacy
entry points, generated bundle, tests and documentation. The operator boundary,
independent grants and pack commands retain their existing contracts.

## Findings and corrections

1. A response completing after a thread change could clear the new conversation's
   draft. The sender now captures its originating selection and only changes that
   selection's state. The browser test holds an actual message POST while the
   operator starts another conversation and types a draft.
2. A delayed definition read could replace the editor and URL after navigation.
   Selection generations discard obsolete reads; route updates and view errors
   also respect the current view. An intercepted definition read reproduced the
   stale URL before the correction and passes after rebuilding the corrected bundle.
3. Enlarged response tables did not reliably respond to horizontal arrow keys in
   Chromium. Focusable table regions now handle those keys explicitly; the browser
   qualifier checks actual scrolling at narrow widths.
4. A symlinked dependency directory made the bundle builder collect zero license
   notices. Package detection now handles resolved paths and fails if no dependency
   notices are collected. The rebuilt editor retains 24 notices.

These corrections are included in the reviewed implementation. No blocking source
finding remains within this review's scope. The new workspace and editor browser
journeys are included in CI so subsequent navigation changes exercise these paths.

## Verification

The complete gate passed on the implementation revision. The following fixture
qualifications passed with the reviewed follow-up assertions. The subsequent
evidence commit changes only this record.

| Command | Result |
| --- | --- |
| `python3 run/verify_skills.py` | Pass: 18 pinned skills, 70 files. |
| `npm run build:operator` and committed bundle/license comparison | Pass: reproducible bundle, 24 dependency notices. |
| `./run/check.sh` | Pass: foundation, factory, product, architecture, specs, secrets and runtime gates. Runtime includes 156 identity/native-skill, 147 platform, 94 collaboration and 46 pack assertions, plus 56 collector and 170 Python tests. |
| `python3 run/verify_pack_browser.py` | Pass: conversations, clarification/follow-up, owned provider authorization/read/revoke, routine controls, keyboard table scrolling, background polling and 18 layout/theme/text combinations. |
| `python3 run/verify_management.py` | Pass: creation, JSON validation, persistence, keyboard file tabs, conflict recovery, long names and desktop/mobile appearance. |
| `python3 run/verify_workspace_browser.py` | Pass with pack enabled and disabled: shared navigation, agent recipient, metadata, history, retained drafts, delayed-response guards, Back/Forward, old bookmarks, drawer focus and appearance controls. No model requests. |
| `python3 run/verify_collaboration.py --browser` | Pass: isolated Hawk/Spider identities, actual operator APIs, retained history, no replay after restart, cancellation, safe rendering and shared text preferences. Zero real GPU requests. |
| `python3 run/verify_pack.py` | Pass: isolated Owl/Shepherd identities, owned-source read, revocation and denial, clarification and parked restart. No live source/GPU requests. |

Rendered synthetic mobile conversation and desktop agent states were inspected.
The browser qualifiers retain additional synthetic previews under `.state` and CI
uploads them. Earlier qualification attempts exposed old landing-page/copy/hash
expectations; they now check the shared shell and canonical record identifiers.

`run/verify_operator_activation.mjs` has updated English assertions and passes
JavaScript syntax checking. Its live save/activate/restart journey was not run;
that command requires separate live-operation authorization. Hosted CI and any
subsequent integration remain separate evidence from these local results.

## Limits

Browser evidence uses Chromium, synthetic conversations and owned temporary
services. It covers keyboard interaction, desktop/mobile layouts, light/dark
appearance and text scaling; it is not a family usability study or full assistive
technology certification. Existing shared trusted-LAN access remains shared.

Deployment, real-model qualification and operator acceptance are separate. This
change does not replace the live service, move Herd to node-home, configure family
storage or grant new household access.

## CI correction and cleanup

The [first hosted run](https://github.com/juangcarmona/herd/actions/runs/49838148699)
failed on `32a6b372d8c5678155162dd9fb5f3a0981dcd8d7`: the workspace browser
journey clicked an agent link while its DOM node was being replaced. The complete
gate, collaboration browser and pack browser had passed; later steps were skipped.

Self-review of correction `a605b6c35dcc50d5ea7ea2876706cfe303a8a03c` traced
two contributing paths. Agents retained old clickable cards during catalog loading.
Also, `popstate` and `hashchange` could render the same route twice, including when
the events reached different animation frames. The directory now clears before
the read; browser restoration ignores an already selected route. Explicit workspace
navigation still performs its requested action.

The regression checks hold the catalog response and assert that stale cards are
absent, then dispatch both location events and assert that the current card remains
connected. These assertions failed before the respective corrections (`4 != 0`
and `false != true`) and pass afterward. No assertion, timeout or CI gate was removed.
The workspace, management and pack browser qualifiers passed on the corrected
application tree. The complete gate is rerun for the corrected PR head; its hosted
result is available on [PR #44](https://github.com/juangcarmona/herd/pull/44).

The owner's cleanup request prompted a reference check across scripts, assets and
the editor module. Removed the permanently hidden duplicate roster and its renderer,
hidden links and breadcrumbs, their unused CSS, an unused callback parameter, a
catch that only rethrew, and a local-storage write with no reader. The editor
qualifier now finds a saved animal through the visible directory. Existing manual
container qualification remains in use; its English status assertion was aligned
with the application. Compatibility projects and historical evidence retain their
callers and contracts. Local `.codex-attachments` are ignored, with their files
preserved. The generated editor bundle was rebuilt from the cleaned source.

The additional manual console qualification required waiting for an asynchronous
history read. Diagnostic hit testing then showed that, with five agents, the sidebar
footer covered the history button. Follow-up self-review of
`f43c5b0ed7d4b7a25a6fab54c83e68bc245f43e4` covers the scrollable sidebar and
the new pointer-hit assertion. The owned five-container qualifier passed, including
server-history recovery, safe markdown, failed-draft recovery, keyboard tabs,
desktop/mobile layouts, identity isolation and restart persistence. Zero real GPU
requests were made; temporary containers and their image tags were removed.

Hosted run `49859618027` passed all required journeys on the earlier corrected
application. Run `49861576165` then exposed an existing one-second timing assumption
in the collaboration test: disk work could consume its root deadline before the
test dereferenced the active ledger result. The bounded-run fixture now allows five
seconds for setup and waits until its actual recorded deadline before asserting
cancellation, rejected effects and restart quarantine. Production deadlines are
unchanged, the separate one-second expired-dispatch test remains, and all 94
collaboration assertions passed locally. The final head receives fresh hosted checks.

## Post-merge authorization return correction

PR #44 merged as `a4793b33ce15354b44313224650292b16db3be4b` after its current-head
checks passed. Its [native push verification](https://github.com/juangcarmona/herd/actions/runs/49874121230)
passed the complete gate and Hawk–Spider journey, then failed the pack browser's
selected-thread assertion after the owned Home Assistant authorization callback.
The [Lighthouse push check](https://github.com/juangcarmona/herd/actions/runs/49874121201)
passed. The failed run remains evidence rather than being replaced by a retry.

Self-review traced the loss to workspace initialization: the callback returns to
`/operator/pack?authorization=homeassistant`, but any query string prevented the
stored conversation from being restored. Rendering the resulting chat route then
cleared the selection. The restoration condition now permits query parameters when
the resolved initial view is chat and no fragment selects another route. Explicit
agent/new-agent links still select their own view; an explicit new conversation
still clears its selection. No authorization or credential handling changes.

The browser qualifier now waits for conversation navigation and its enabled send
control before checking the callback result, then verifies that the retained answer
is visible. Reload also waits for initial navigation requests to settle. Previously,
checking only the callback pathname could inspect storage before module initialization
and let the defect pass. This readiness check is the process improvement for the
finding; no new gate or retry was added.

The strengthened qualifier reproduced the original identifier-versus-null failure
before the source correction. It passed after rebuilding the control plane, including
owned authorization, read/revoke, routine controls, the 18 layout/theme/text combinations
and background polling. The review is self-review by the implementing Codex agent
using the pinned `review-pr` method. Fresh hosted checks bind the correction revision;
production replacement and real household acceptance remain separate.

The enabled and disabled workspace qualifiers also passed after the correction,
including explicit new conversations, fragment routes, retained drafts and agent
links. The complete local gate passed before the one-line source correction;
the corrected control-plane build, pinned-skills verification and source-secret
check passed afterward. Hosted verification supplies the complete corrected-head gate.
