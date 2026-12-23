# ADR 014 — Herd as the Telegram entry point for bounded work

Review checkpoint, 23 December 2026: the family release already supports admitted shared reads and interactive writes through DomusMind's sole receiver. This is a proposed future channel design, not a description of a receiver transfer. Compare retaining that receiver with a qualified Herd handover. [Issue #83](https://github.com/juangcarmona/herd/issues/83) tracks the decision.

Status: proposed. The current DomusMind receiver decision still applies.

## Context

Herd has trusted publishers for existing missions and a bounded agent gateway.
The family Telegram integration assigns continuous reception to DomusMind,
which also owns household authorizations and group disclosure. The proposed
flows require one entry point for household requests and Herd missions.
[DomusMind Telegram ownership decision](https://github.com/juangcarmona/domusmind/blob/a3a7b3004c65b05cb65a1ec3fe7f17ec418e86a7/docs/architecture/09-architecture-decisions/ADR-0014-own-telegram-polling-and-publications-in-domusmind.md)

## Proposed decision

Use a Herd inbound Telegram adapter for enrolled bots and route explicit,
eligible messages into bounded work admission. Preserve the existing
kernel-authenticated agent and exact-capability boundaries. Route household
operations through a typed connector for an independent family application. The
family application retains identity binding, household authorization and
approval of household changes. Herd collects current Telegram membership
evidence under the receiver's authority. The family application evaluates
that evidence, the member's scope and the recipient audience before releasing
household results. Herd sends only while the matching destination and
authority are current. Telegram membership checks and delivery are separate
operations.

Keep one continuous receiver and update checkpoint owner per bot. A pilot can
use a separately enrolled bot and group or use an explicit handover of the
existing family bot. A handover needs both products to agree on paired identity,
audience invalidation, update ownership, in-flight work, deduplication and
rollback. Preserve the tested receive path and avoid replay of uncertain work.
Keep existing independent publishers eligible under their original destination
and approval policies. The architecture introduces no second continuous
receiver for a bot and assumes no shared database.

## Alternatives and consequences

Keeping DomusMind as the receiver and forwarding admitted agent requests would
preserve the current family receiver and minimize cutover work. It would leave
DomusMind mediating family bot traffic for Herd missions as well as its own
household functions. A distinct Herd pilot offers a way to verify a reusable
entry point before committing to any handover.

Putting reception in Herd adds an authenticated cross-product contract for
household identity, authority, disclosure and outcomes. Pairing alone cannot
supply that contract. If membership or authorization evidence is unavailable,
the household operation or publication is unavailable. The agent result stays
bounded by the source and destination permissions.

Review the [runtime sequences](../06-runtime-view/telegram-and-integrations.md)
and [draft Product Change](../../product/changes/active/chg-telegram-agent-requests/change.md)
before accepting a receiver change.
