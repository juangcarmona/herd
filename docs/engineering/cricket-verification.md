# Cricket verification and local activation

Evidence recorded on 2026-12-12. Runtime implementation was verified at
`99a869c5f774f560f69a01554a11f22ac2d811c7`; subsequent documentation records the
outcomes without changing that implementation. The bounded owner request covers
local nightly conference research and Telegram notices. Further missions and
automatic submissions are not implemented.

## Repository and independent review

The complete `./run/check.sh` gate passed at the implementation revision, including
156 compatibility checks, 89 platform assertions, 72 collaboration assertions,
56 collector tests, 79 other Python tests and the pinned skill catalog. The
targeted suites include 17 Cricket tests and 15 Telegram tests. Product validation
reported 16 existing warnings and no errors.

Independent review used a separate checkout and the pinned `review-pr` method,
with base `9021c0a` and final implementation `99a869c`. Reproduced findings about
primary-source outage reporting, snapshot encoding limits, delivery blocking and
.NET JSON escaping were corrected with regressions. Delivered-opportunity
selection starvation and real-model text overruns were also corrected. Final
review reported no blocking findings. An entity-heavy collector-to-gateway-to-
isolated-agent regression passed with fake inference. Review is separate from
owner acceptance and merge authorization.

## Container qualification and local runtime

Native runtime code is unchanged since
`3e64a14433da65ef4d1017a18a0133baa7b9ce2b`. The versioned image
`herd-agent:cricket-3e64a14` has image ID
`sha256:a2e63ee6de2e3d7bd28109ea2f552563323db7eca0d4f85f3393a680cd5e8eda`.
Container qualification passed with five temporary containers and fake inference:
distinct kernel identities, default deny for an unknown animal, denied direct
network egress, read-only roots, shared inference peak one and restart persistence.
That qualification made no real inference requests.

The local candidate was activated while idle, preserving existing animal grants
and state volumes. All five readiness endpoints passed. Cricket uses dedicated
UID 62100, port 17645 and the sole conference snapshot-read grant. The existing
inference process was unchanged. Private runtime configuration, deployment backups,
raw observations and credentials remain outside source control.

## First live research, delivery and schedule

Live public discovery produced six verified candidates. Three bounded manual
assessments used six real model requests, 27,371 actual tokens and three scoped
snapshot reads. The first attempts exposed text-length handling; after correction,
the completed research retained three recommendations. Its completed-day record
prevents another model assessment for that date. The earlier failure alert was
marked recovered after success.

Telegram accepted all three recommendation messages and the local delivery
receipts were persisted. Receipt on the owner's phone has not been confirmed.
No applications were submitted.

Both user timers are enabled and active: research at 03:00 Europe/Madrid and
daytime notice checks every fifteen minutes from 09:00 through 21:45. The next
research trigger was reported as 2026-12-13 02:00 UTC, corresponding to 03:00 Madrid.
This verifies installed scheduling; the next unattended nightly execution has not
yet occurred. Notification code independently enforces quiet hours.

The initial private profile contains stated interests and public writing links.
Comprehensive biography, writing-style learning, other CFP platforms, in-group
commands and additional missions remain unimplemented. Operational limits and
recovery are described in [the Cricket runbook](../operations/cricket.md).
