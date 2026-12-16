# Agent individual catalog review and verification

Repository: `juangcarmona/herd` (ID `1491140602`). Work item: [#47](https://github.com/juangcarmona/herd/issues/47).
Pull request: [#48](https://github.com/juangcarmona/herd/pull/48).

## Reviewed revision and method

Production source reviewed and verified: `2fa8c835fad89a0f25185be96a4df438284e4b64`,
based on `8e1db2073cfb8b8c9f198b99f5378b675287bd30`.
The follow-up records this evidence, completes the delivery tasks and captures
screenshots with reduced motion. Production code is unchanged from the reviewed
revision.

Review type: self-review using the repository-pinned
[review-pr method](../../.agents/skills/review-pr/SKILL.md), version 0.1.2,
SHA-256 `6a30f2e699b81d9a9ab1d929553d437a6598fbf8f5369d9c2b99c6e65782b09d`.
This is not independent review or owner operational acceptance.

Reviewed the complete diff, affected callers, SQLite import and recovery,
revision conflicts, profile/voice snapshots, presentation versus authenticated
identity, archival restrictions, independent grants, operator transport/origin
checks, generated bundle and operator journeys. No unaddressed material defect
was found within this scope.

## Findings and corrections

- Opening the creation route before any agent was selected treated uninitialized
  presentation fields as an unsaved draft and skipped the creation template.
  The editor now distinguishes an uninitialized document from an edited draft.
  The browser journey opens the creation route directly before any prior edit.
- Cancelling a second profile selection could reset its reference to the saved
  profile rather than the profile currently being edited. The editor now retains
  the last accepted choice; the browser selects one profile, rejects a second,
  and checks that the first reference remains.
- Individual-field diagnostics originally pointed into the JSON editor even
  though presentation lives outside the manifest. Diagnostics now identify the
  individual form fields and focus their associated controls, with readable
  validation feedback and invalid-state attributes.
- The original allocation regression mutated JSON after database migration,
  which no longer changes authoritative state. The regression now supplies a
  separate invalid legacy import and asserts that no database is created.
  Additional import checks preserve an existing active UID, port, definition,
  draft and unchanged JSON recovery source.

## Verification observed on the reviewed production source

- `./run/check.sh`: passed. This includes Lighthouse, factory, product,
  current citations, architecture, OpenSpec, secret checks and the runtime suite.
  Runtime results include 156 compatibility checks, 148 existing platform
  assertions plus the new individual-catalog checks, 94 collaboration assertions,
  46 pack assertions, 56 collector tests and 171 Python tests. Existing unrelated
  product warnings remain visible; no missing or stale product gate was waived.
- `python3 run/verify_collaboration.py --browser`: passed with two real temporary
  containers, distinct kernel identities, fake inference, restart/cancellation
  checks and zero real GPU requests.
- `python3 run/verify_pack_browser.py`: passed, including owned provider
  read/revoke, routine controls and 18 viewport/theme/text combinations.
- `python3 run/verify_workspace_browser.py`: passed with conversations both
  enabled and disabled, same-origin navigation and retained records.
- `python3 run/verify_management.py`: passed creation, syntax validation,
  persistence, keyboard file tabs, conflict recovery, two named suricatas,
  profile versions, cancelled selection, stable ID/display-name editing,
  archive/restore and responsive species portraits. The final capture repeats
  this journey with reduced motion to avoid recording intermediate theme colors.
- `python3 run/verify_pack.py`: passed isolated Owl–Shepherd consultation,
  attributed owned-source reads, revocation/fresh denial, clarification and
  parked restart, with no live source or GPU requests.
- Rendered inspection covered the named-individual editor and directory in
  desktop/mobile light/dark views. Synthetic previews remain in
  `.state/management-previews/` and the existing CI browser artifact; private
  runtime data and generated screenshots are not committed.

Native CI for source `2fa8c835fad89a0f25185be96a4df438284e4b64` passed:
[Herd verification](https://github.com/juangcarmona/herd/actions/runs/49930309009)
and [Lighthouse guardrails](https://github.com/juangcarmona/herd/actions/runs/49930309007).
Any later head requires its own current native checks; these links do not certify
another revision.

## Delivery boundaries and process improvement

The owner-approved [Product Change](../product/changes/completed/chg-agent-individuals/change.md)
was applied locally. [ADR 011](../architecture/09-architecture-decisions/011-agent-individual-catalog.md)
records the architecture. Source review, local verification and PR readiness do
not establish merge, production migration, deployment, actual-model personality
acceptance or household authority.

Archival applies to undeployed, non-pending individuals. Deployed retirement
still needs a supervised flow that reconciles conversations, routine references
and revocation. No source grants, provider accounts, runtime restarts or model
changes were introduced by this delivery.

The smallest process improvement is part of the existing verification paths:
keep direct creation, cancelled profile selection and authoritative-store migration
regressions in the ordinary platform/browser gates. Capture theme evidence with
reduced motion. No extra approval layer or delivery workflow was added.
