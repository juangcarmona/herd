# Hawk–Spider candidate verification

Runtime and harness snapshot: `9613fd9f120f5316c0e49ed7c83308d72fe529d9`.
Product apply checkpoint: `6aba44b7f0af9718e7388dcfddafbd3d752e6ee9`.
This record concerns a synthetic local candidate, separate from the deployed
application, owner integration and real-model qualification.

## Checks and boundaries

The complete gate `./run/check.sh` passed after the review fixes and candidate documentation updates. It includes 156 legacy/contract assertions,
78 platform assertions, 72 collaboration assertions, 56 collector tests and
32 other Python tests. The original 18 operational skills and 70 pinned files
remain intact. Product validation has 59 canonical artifacts, zero errors and
16 visible modeling warnings. All 83 product citations are current. ArcShape
validates its twelve sections; strict OpenSpec and secret checks are included.

`python3 run/verify_collaboration.py --browser` publishes the candidate into a
unique temporary image and starts two actual isolated containers under distinct
kernel UIDs. It uses synthetic inference and a synthetic route collector. The
successful investigation performs four model requests and one gateway read;
shared inference occupancy peaks at one. Reported token usage comes from the
synthetic upstream, not a GPU measurement.

The fixture checks exact-content create replay and conflicting replay, strict
bodies and origins, filtered discovery, forged identity headers, unknown UIDs,
TCP/Unix endpoint separation and unparented run denial. Completed history survives
a gateway restart without repeating inference. It cancels actually admitted work,
kills a gateway with another request still running and verifies uncertain recovery
and persistent quarantine before further upstream effects.

The browser drives actual operator endpoints and workers. Its one injected HTTP
failure checks draft/idempotency recovery; the successful investigation is not an
API mock. It verifies delegation and captured evidence, reload, cancellation,
literal unsafe text, retained definition editing and keyboard navigation. Desktop
1500px and mobile 390px renders pass in both themes with no script errors or page
horizontal overflow. The local screenshots are regenerable artifacts under
`.state/collaboration-previews`; CI retains the same previews as an artifact.

## Independent review

A separate checkout reviewed `f2e7026` against the approved contract head
`a8704ae8747c2e23fe523e6b210c0405003cbf22`, then rechecked through `9613fd9`.
It reproduced four production defects, all corrected:

- Persisted pending model reservations now quarantine inference before restart
  recovery, including terminal or expired investigations.
- The ledger and its cancellation token enforce the parent deadline; dispatch
  rechecks the server-owned run before each upstream attempt.
- Collaboration uses the same activated manifests as the gateway and AgentHost,
  including effective budgets and requested capabilities.
- A valid standalone run admitted before a new investigation can finish; later
  unparented tickets remain denied and collaborative claims wait for the busy run.

Regression assertions cover each correction. The reviewer independently executed
72 collaboration assertions with native SQLite 3.54.0 and reported no remaining
actionable findings at `9613fd9`. Review also corrected authenticated readiness
probes in the harness and strict-configuration rollback instructions.

## Dependency and process evidence

Microsoft.Data.Sqlite and its Core package are pinned to 10.0.16. Their official
NuGet packages declare MIT licensing and source commit
`70751fcf866e05a69b085a8d9e233b5da81aef80`; package bytes and SHA-512 digests
were inspected from the official flat-container feed. Resolved SQLitePCLRaw
packages are 2.1.14; tests load native SQLite 3.54.0. The database is private
(0600 inside a 0700 directory), schema-versioned, and a consistent SQLite backup
was restored and read successfully. The NuGet advisory check reported no known
vulnerable Core dependencies at verification time; it does not prove absence.

The concrete process improvement is the new process/browser step in Herd's owned
CI workflow. Unit assertions alone missed the server lifetime and recovery
boundary; CI now exercises the actual gateway, SDK agents, kernel identities and
browser without depending on live infrastructure. No unattended worker activation
or deployment is implied. The owner still approves and merges the PR; exact
merge-SHA checks and operator acceptance follow the supervised delivery runbook.
