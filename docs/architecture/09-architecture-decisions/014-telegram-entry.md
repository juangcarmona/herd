# ADR 014 — Separate Telegram reception for the private Shepherd pilot

Status: proposed.

## Context

DomusMind owns continuous reception and scheduled Agenda publication for its
family-group bot. The first Herd experiment needs a separate private Telegram
bot, one invited adult, Shepherd and one bounded Agenda read. The family's
scheduled Agenda must work with Herd and inference offline.
[DomusMind receiver decision](https://github.com/juangcarmona/domusmind/blob/a3a7b3004c65b05cb65a1ec3fe7f17ec418e86a7/docs/architecture/09-architecture-decisions/ADR-0014-own-telegram-polling-and-publications-in-domusmind.md)

## Proposed decision

Herd owns the test bot's sole receiver, cursor, deduplication, work admission,
bounded execution and transport. A typed, service-authenticated DomusMind
connector resolves the proven numeric sender and destination to one adult and
enforces current membership, Agenda scope and consent. DomusMind returns a
minimized projection and decides whether that specific result may still be
delivered to the same destination. Link proof comes from an authenticated
DomusMind session and expires after one use. The bot token conveys Telegram
transport authority only.

Use an explicit original private invocation. Herd applies exact independent
grants through the kernel-authenticated gateway and admits one transient
Shepherd run through shared local inference admission. Use an approved local
profile, with no alternate route. Keep questions, projections and answers in
transient memory. Keep only a protected checkpoint, deduplication records and
redacted outcomes, with no payload in Pack, logs or telemetry.

Revalidate immediately before transmission. If authority has changed or cannot
be established, withhold the result. Authorization and Telegram delivery are
separate network operations. Revocation before the final check prevents a send.
Content already accepted by Telegram cannot be recalled by this protocol.
Record uncertain delivery and require reconciliation before a person considers
a new request. A restart cannot resend an uncertain reply.

## Alternatives and consequences

A dedicated bot adds a credential and receiver to operate. It allows pausing the
pilot without altering group reception or the existing publishers. Forwarding
requests through the family bot would couple the experiment to the group
audience contract. Transferring that bot would also require joint acceptance,
one cursor handover, in-flight reconciliation and a tested rollback.

## Decisions for acceptance

- Confirm the separate private bot boundary and require genuine group Agenda
  qualification in DomusMind before trying real users or data.
- Agree the exact DomusMind client identity, binding lifecycle, disclosure
  contract and revocation boundary, including the interval between a fresh
  allow and the start of transmission. Approve the first projection and read
  window. Evaluate reuse of the selected-child connector with DomusMind #387.
- Agree the local model profile and end-to-end content handling, pause and
  reconciliation procedures, cursor recovery, retention and acceptance
  evidence. A synthetic experiment can exercise the proposed behavior now.
- Decide separately whether to explore a family-bot handover. The birthday,
  public talks and household status sequences each require independent product
  acceptance. Managed triggers have their own acceptance and schedule owners.

See the [runtime design and contract](../06-runtime-view/telegram-and-integrations.md)
and [draft Product Change](../../product/changes/active/chg-telegram-agent-requests/change.md).
