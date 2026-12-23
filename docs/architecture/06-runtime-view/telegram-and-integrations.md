---

Review checkpoint, 23 December 2026: the family release already supports admitted shared reads and interactive writes through DomusMind's sole receiver. This is a proposed future channel design, not a description of a receiver transfer. Compare retaining that receiver with a qualified Herd handover. [Issue #83](https://github.com/juangcarmona/herd/issues/83) tracks the decision.
title: Telegram, integrations and work triggers
description: Proposed sequences for Telegram requests, external application ports and operator-managed work triggers.
---

# Telegram, integrations and work triggers

Status: proposed. The sequences describe the target behavior. Today Herd has
trusted Telegram senders and a bounded specialist gateway. The current family
bot's continuous receiver belongs to DomusMind. See the [proposed receiver
decision](../09-architecture-decisions/014-telegram-entry.md).

<!-- pdac:cite id="BR-EXACT-GRANTS" digest="sha256:3c591f61727c3379805e3ed2c9b40294d3c17fca58a5dbb226f5209d42ce3fe8" -->
<!-- pdac:cite id="FR-CONFIRMED-READ-ROUTINE" digest="sha256:feff81d1605b493926e10d455773a1f8d427a88b582e8bc498cfc9940c3a3cd7" -->

## Ports and adapters

Herd owns work admission, specialist dispatch and bounded execution. Use
transport-neutral application ports to admit an addressed request or a job
occurrence, obtain scoped information, request a supported external operation
and return a result to an authorized audience. Reuse the gateway and ledger
for agent work. Owl selects eligible specialists. The gateway applies the
independent grants and gives each specialist its own bounded execution.

| Direction | Adapter examples | Responsibility |
| --- | --- | --- |
| Inbound | Telegram receiver, operator workspace, authenticated service client, scheduler | Identify the caller or trigger, map the request to a configured operation and preserve its correlation and deadline. |
| Outbound application | Published family application connector over a typed HTTP API or selected MCP tools | Carry the requesting member and audience context in an authenticated contract. The family application owns Inbox, Agenda, approval and disclosure. |
| Outbound knowledge | YAKER search client or another approved knowledge provider | Query an explicit scope and return passages with references and revisions. The application owns access to the underlying documents and what can be shown to a person or group. |
| Outbound observation or delivery | Home Assistant, public source collector, Telegram sender | Read or publish through the fixed contract. Retain source freshness or a bounded delivery receipt. |

An operator may register an approved adapter and configure its endpoint using
a reviewed, versioned contract. Publishing a contract makes it discoverable for
review. A connection identifies the
adapter, endpoint, credential reference, permitted operations and resource
scope. A versioned OpenAPI description or MCP tool inventory can inform review
and compatibility checks. Expose only selected HTTP operations or MCP tools
with reviewed argument and result schemas. An endpoint, a discovered tool or an
agent manifest supplies no grant. A model selects from permitted capabilities.
Trusted configuration supplies the transport, destination, credentials, timeout
and invocation limits. Unknown operations, contract drift and missing grants
block use. Apply the same review to an adapter published by another team.
[Existing bounded DomusMind MCP adapter](../05-building-block-view/shepherd-domus-agenda.md) ·
[MCP tool specification](https://modelcontextprotocol.io/specification/2026-07-28/server/tools)

The birthday example uses a **family application connector**. DomusMind is a
candidate implementation with an existing Inbox and Agenda. The proposed
connector needs a contract that can prepare a draft and return results safe for
the requesting group. The existing selected-child MCP integration implements
scoped reads and cannot stage a draft or authorize disclosure to a Telegram
group. The connector can run as an independent service. Herd consumes its
contract without a cross-repository project reference. DomusMind already uses a
similar outbound port for a synthetic YAKER pilot. Moving household documents
through that connector requires a separately approved access mapping.
[DomusMind YAKER pilot](https://github.com/juangcarmona/domusmind/blob/a3a7b3004c65b05cb65a1ec3fe7f17ec418e86a7/docs/integrations/yaker-development.md)

## 1. Capture and ask about a birthday

The family uses keyboard dictation to send an explicit text mention. Ordinary
group messages create no work or context. Herd collects current group evidence through its trusted receiver. The family
application checks that evidence against the linked household member and
current audience. It uses the message correlation to avoid duplicate drafts and returns only details permitted for
the group. Approval happens in the family application. An ambiguous member or
date stays pending for review.

```mermaid
sequenceDiagram
    actor P as Parent
    participant T as Telegram
    participant H as Herd
    participant F as Family application
    actor R as Other parent
    P->>T: @Herd Alex has a birthday party Tuesday at 5:30 p.m.<br/>Alex needs to wear a costume
    T->>H: Addressed message with sender and group
    H->>H: Check binding, scope and duplicate delivery
    H->>F: Prepare a plan draft for this member and audience
    F->>F: Check household access and stage one draft in Inbox
    F-->>H: Draft pending and authenticated review link
    H-->>T: Draft saved · Review in Inbox
    P->>F: Review and confirm the draft
    F->>F: Save one confirmed plan in Agenda
    F-->>P: Plan confirmed
    R->>T: @Herd when is Alex's next birthday party?
    T->>H: New addressed question
    H->>F: Read the next confirmed plan for Alex and this audience
    F-->>H: Sharing decision and permitted plan details
    H-->>T: Tuesday at 5:30 p.m. · Wear a costume
```

For DomusMind this needs a Product Change covering capture from an authorized
channel, a deep link to the authenticated Inbox review and an authorized Agenda
query by participant and kind of plan. Current Telegram requests to make
changes direct people to Inbox for manual capture. Inbox needs to retain
the plan participant through approval. A start without an end time is already
a product requirement. Align the existing plan validation with it instead of
inventing a duration. Group results read the confirmed plan and disclose only
approved details.
[Current Telegram behavior](https://github.com/juangcarmona/domusmind/blob/a3a7b3004c65b05cb65a1ec3fe7f17ec418e86a7/docs/product/model/requirements/functional/fr-telegram-reply.md) ·
[Plan scheduling requirement](https://github.com/juangcarmona/domusmind/blob/a3a7b3004c65b05cb65a1ec3fe7f17ec418e86a7/docs/product/model/requirements/functional/fr-calendar-schedule-plan.md)

## 2. Find public talks and publish on demand

The same publication request can originate in Telegram or the operator
workspace. The approved speaker and destination come from configuration.
The public talks agent checks scheduled appearances against organizer
sources. Cricket's existing research checks calls for speakers. That is a
different search operation, and its existing notices retain their own setup.

```mermaid
sequenceDiagram
    actor P as Requester
    participant T as Telegram
    participant H as Herd
    participant O as Owl
    participant A as Public talks agent
    participant S as Organizer sources
    alt From Telegram
        P->>T: @Herd find my upcoming talks and post them
        T->>H: Addressed request in an enrolled group
    else From the Herd workspace
        P->>H: Find my talks and post to the approved group
    end
    H->>O: Admit request for configured speaker and destination
    O->>A: Delegate public session research through the gateway
    A->>H: Request scoped public session evidence
    H->>S: Check organizer schedules and session pages
    S-->>H: Speakers, dates and canonical links
    H-->>A: Verified source evidence
    A-->>O: Supported talks and source links
    O-->>H: Proposed publication content
    H->>H: Recheck publication authority and destination
    H->>T: Publish to the configured talks group
    T-->>H: Delivery acknowledgement or uncertain outcome
```

Use the current operation-specific publisher when it matches the destination
and delivery policy. A definite failure and an uncertain acknowledgement have
different outcomes. Reconcile uncertain delivery before resending. Approved
audiences and credentials stay outside the specialist.
[Cricket runbook](../../operations/cricket.md) ·
[Dolphin runbook](../../operations/dolphin.md)

## 3. Ask for the general state of the house

A household member asks for a summary for a configured house. Shepherd reads
authorized Home Assistant states through the gateway. Owl may consult Suricata
through its own grant when the person also requests infrastructure status.
Source freshness and missing data remain visible. Household disclosure is
checked again against the current audience before sending the summary.

```mermaid
sequenceDiagram
    actor P as Household member
    participant T as Telegram
    participant H as Herd
    participant O as Owl
    participant S as Shepherd
    participant A as Home Assistant
    participant F as Family application
    P->>T: @Herd how is the house doing?
    T->>H: Addressed request in the family group
    H->>F: Verify member, house scope and group audience
    F-->>H: Current authorized household scope
    H->>O: Admit a read-only assessment for that scope
    O->>S: Delegate permitted household reads through the gateway
    S->>H: Request scoped sensor states
    H->>A: Read through the configured adapter
    A-->>H: States, timestamps and availability
    H-->>S: Bounded readings
    S-->>O: Findings and gaps
    opt Infrastructure requested and separately authorized
        O->>H: Request a scoped Suricata assessment
        H-->>O: Infrastructure summary with freshness
    end
    O-->>H: Summary and source freshness
    H->>F: Recheck audience and request a shareable summary
    F-->>H: Authorized projection or denial
    H-->>T: One summary or a safe unavailable response
```

For sensed values that live outside the family application, the disclosure
contract must cover their categories and logical resources before Herd can use
them in a group. Enforce the home's membership decisions and Herd's source
grants independently. An infrastructure-only operator group can use its own
configured disclosure policy. A scheduled or manual report can reuse the same
assessment. Home Assistant retains control of automation.
[Shepherd reads](../05-building-block-view/shepherd-home-assistant-reads.md) ·
[Suricata sender](../../operations/telegram-notifications.md)

## Trigger control and existing jobs

A trigger starts a defined job. Its activation, the job's source permissions
and the delivery policy are independent. Treat an explicit Telegram mention as
an inbound request. Treat manual Run now and a calendar slot as distinct
occurrences of a configured job. The first operator controls can support manual
and recurring jobs. Other authenticated events can use the admission contract
once each event source and allowed action have been reviewed.

| Existing job | Present controls | Candidate for managed triggers |
| --- | --- | --- |
| Cricket research | Separate user systemd timer. Its template starts research at 03:00 Europe/Madrid. The runbook also describes a supervised research run. | Inspect or change the research schedule while preserving the approved sources and job. |
| Cricket delivery | Separate user timer checks each quarter hour from 09:00 through 21:45 Europe/Madrid. The notifier independently enforces its delivery window. | Show the delivery window and receipts independently from research. |
| Dolphin edition | Supervised research, saved preview and explicit selection for publication. The runbook treats any unattended publication schedule as unapproved. | Manage a draft-only research schedule separately from approval of each edition. |
| Suricata notifications | Optional user timer checks an existing assessment every five minutes. It does not initiate a new assessment. | Show assessment freshness and notification outcome separately. |
| Pack read-only routines | The Herd workspace supports a local daily/weekday schedule, timezone, pause, resume and Run now. | Reuse its occurrence, pause and outcome semantics where the job permits them. |

Cricket's schedules can currently be changed through operator-owned systemd
configuration. A timer override changes when the job wakes. The notifier still
checks its independently enforced delivery window. Cricket's timer templates
use persistent catch-up, while Pack routines skip elapsed slots on resume.
Migration must preserve or explicitly change that policy for each job.
Dolphin's current safe entry is the supervised research and preview workflow.
Use the [Cricket runbook](../../operations/cricket.md) and
[Dolphin runbook](../../operations/dolphin.md) for a test. Source templates show
intended schedules. Installed unit state and actual transport receipts provide
separate evidence. See [pack routine controls](../../operations/pack-conversations.md#confirmed-read-only-routines).

For managed jobs, display the owner, timezone, next run, last execution and last
delivery. Preview computes the schedule without starting work. A new schedule
starts disabled. Preserve a stable slot identity across edits and restarts,
give manual requests their own identity, and make overlap and missed-slot
policies explicit. Report source failures separately from empty results. Keep
interrupted or unacknowledged work uncertain. Reuse the existing Pack semantics
for daylight-saving transitions where applicable. When migrating a legacy
timer, verify the existing owner and last occurrence, pause that owner and
transfer once under supervision before enabling a new schedule.

## Product Changes and delivery order

| Draft | Product boundary |
| --- | --- |
| [Managed integrations](../../product/changes/active/chg-managed-integrations/change.md) | Configure and verify approved connections and separately grant capabilities. This can start with one typed connection. |
| [Telegram agent requests](../../product/changes/active/chg-telegram-agent-requests/change.md) | Admit explicit requests and return an authorized reply or publication. Pilot one bot and group with a narrow operation. |
| [Managed triggers](../../product/changes/active/chg-managed-triggers/change.md) | Preview, run, schedule and pause supported jobs without changing source or delivery authority. Can start independently with read-only routines. |

The birthday workflow needs separate acceptance in the chosen family
application. For DomusMind, this means its own Product Change and a
cross-repository review of receiver ownership. The public talk search needs
an approved source contract. A general MCP registry, migration of all timers
and unattended external publication are unnecessary for proving the three
flows. Prepare delivery specs in OpenSpec after accepting the relevant product
scope. Production changes and live tests require separate authorization.
