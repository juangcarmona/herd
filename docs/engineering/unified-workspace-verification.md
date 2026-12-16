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
