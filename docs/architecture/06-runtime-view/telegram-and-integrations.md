---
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

## First delivery: private Shepherd pilot

DomusMind keeps polling its family bot and owns the scheduled group Agenda.
Qualify genuine family-group delivery, audience changes, revocation, restart,
repeated slots and uncertain delivery in
[DomusMind #401](https://github.com/juangcarmona/domusmind/issues/401) before
using real people or data in this pilot. The synthetic experiment can run
independently. The private bot is a distinct Herd credential and receiver.

For the experiment, accept an original private `/agenda <question>` invocation.
Approve one adult, one operation, one run, one model interpretation and at most
one Agenda read for a permitted household-local day. Today and tomorrow are
candidate day selectors for the contract review. A bounded local Shepherd
interpretation returns a typed day selector or clarification. The model
receives only the bounded question and has no access to credentials, destination,
membership, Agenda tools or a publication channel. After a successful read,
Herd formats only the source-approved fields using a fixed attributed template
in plain text. If local inference fails, use a fixed unavailable status only
while the private link remains current. There is no cloud fallback.

```mermaid
sequenceDiagram
    actor U as Linked adult
    participant T as Herd private Telegram bot
    participant H as Herd receiver and gateway
    participant S as Shepherd via approved local inference
    participant D as DomusMind
    U->>T: Original private Agenda request
    T->>H: Bot update
    H->>H: Claim update and checkpoint atomically
    H->>D: Resolve current link and read scope
    D-->>H: Current request-scoped authorization or denial
    opt Authorized
        H->>S: Interpret one bounded Agenda question
        alt Model available and selector allowed
            S-->>H: Typed day selector
            H->>D: Read one bounded authorized Agenda day
            D-->>H: Minimal projection and expiring result reference
            H->>H: Prepare reply and persist send-attempt metadata
            H->>D: Recheck this result for the original destination
            alt Still permitted
                D-->>H: Fresh disclosure decision
                H->>T: One attributed reply
                T-->>H: Acknowledged, rejected or unknown
            else Revoked or unverifiable
                H->>H: Discard reply without disclosure
            end
        else Local model unavailable
            H->>D: Recheck current private link for a generic status
            opt Link still current
                H->>T: Fixed unavailable status
            end
        end
    end
```

### Contract needed from DomusMind

Use a versioned, fixed service-to-service interface over private HTTPS. The
following are logical operations for agreement, independent of HTTP route or
MCP tool names. Trust Telegram transport evidence only from the enrolled
authenticated Herd receiver. Treat identifiers and authorization references as
private and keep them out of telemetry and model context.

| Operation | Input and decision |
| --- | --- |
| Prove link | One-use, short-lived, session-bound pairing challenge from DomusMind. The private bot proves the actual numeric bot, sender and chat. DomusMind validates the authenticated adult's confirmation and current membership, then binds that exact tuple. Define expiry, unlinking, replay denial and what invalidates outstanding grants. |
| Resolve | Fixed integration identity plus numeric bot/sender/private destination, allowed operation and opaque request identity. DomusMind resolves member, household, active consent and read limits. A bot token, username, forwarded message or caller-supplied member ID grants nothing. |
| Read | Same request context and a bounded day selector. DomusMind verifies current membership, grant, requested window and permissions. Return only allowed fields for the day, its authoritative IANA zone, provenance and an expiring opaque result reference tied to the exact projection, request, grant and destination. Distinguish authoritative empty from denied, incomplete and unavailable. Agree field allowlist, size limits, timeout and contract version. |
| Authorize delivery | Same destination and result reference. Re-check the link, member and grant, projection visibility and freshness. Return an explicit allow with a tight validity interval or deny. Change, expiry, network failure or malformed response suppresses the reply. A fixed status without family content still requires a current link. Revalidation follows rendering and immediately precedes transmission. |

The [selected-child connector](../05-building-block-view/shepherd-domus-agenda.md)
already provides fixed MCP transport with bounded payloads, private OAuth
storage and rotation, current source read authorization, authoritative timezone
and date handling, and uncached family evidence. Review those pieces with
[DomusMind #387](https://github.com/juangcarmona/domusmind/issues/387).
Its configured selected-child projection and `children-agenda` grant carry
neither the Telegram identity nor the result-specific delivery decision.
A successful OAuth refresh, agenda read or replay receipt supplies no
disclosure authority. Keep the existing connector scope and grants intact.

### Checkpoint, recovery and privacy

One receiver holds an exclusive lease for the test bot. Process updates in
received order. Atomically claim each bot/update key and record the next
checkpoint before confirming it to Telegram with a higher polling offset.
Persist only the necessary transport metadata, opaque work ID and outcome.
Reject forwarded, edited, group, unsupported and unrelated updates without
admitting work. A claim interrupted before send expires without re-execution.
Persist an attempt before any possible transmission. Classify a lost
acknowledgement, timeout after dispatch or restart with an open attempt as
uncertain. Reconcile under supervision without replaying the old payload.
A definitive rejection and a successful API acknowledgement are distinct
outcomes. Device receipt is separate evidence. Define a bounded retention and
restart procedure including offset recovery after idle update-ID discontinuity
before real activation. [Telegram polling](https://core.telegram.org/bots/api#getupdates) ·
[Telegram sending](https://core.telegram.org/bots/api#sendmessage)

Use the gateway, exact execution grants and shared admission. The current Pack
host persists message content, so the pilot needs a separate transient path
through the existing boundaries. Exclude question, projection, generated data,
reply, numeric person/chat identifiers, bot-token URLs and credentials from
durable execution payloads, Pack, logs, traces and metric labels. Retain
finite outcome codes, durations and random execution correlation only in
telemetry. Pause and revoke independently of the group bot. No queue or
delivery receipt may retain family text for later attempts.

On Bastion, require one disabled-by-default receiver for the test bot, private
secret and checkpoint storage, outbound Telegram HTTPS and a private verified
TLS route to DomusMind on Node-Home. The exact inference allowlist must resolve
to local serving only. Test end-to-end redaction at the gateway, downstream
model route, service logs and shared OpenTelemetry backend. Verify restart,
pause, credential rotation and unchanged group Agenda with Herd stopped before
real activation. The [synthetic test](../../../tests/test_private_shepherd_pilot.py) exercises control flow against fakes
and leaves deployment and live qualification pending.

### Local consumer contract evidence

The [consumer fixture](../../../tests/test_private_agenda_contract.py) exercises
the private pilot against the DomusMind handoff at
`dc174a89e04c6fd9ceed7cfe40759944376dab31`.
The versioned test exchange starts with one pre-linked synthetic adult, one
private bot and an explicit selected-child grant. It checks a single
household-local day, scope and destination changes, projection revision,
expiry, one-use delivery authority, restart and uncertain delivery. Positive
transport evidence travels through the existing gateway and fixed HTTPS MCP
read. The test captures Pack state, local receipts and logs, and correlated
OTLP signals from that gateway. [Provider handoff](https://github.com/juangcarmona/herd/issues/66#issuecomment-7923526234)

Herd revision `fe0d2bf4bdf49a5f6f4178b1f582e81571ccbf50` reproduced the
wire mismatch. Its selected-child connector sent 14–15 December for a request
for 15 December 2026 in Europe/Madrid. The compatibility fix sends
`from = to = 2026-12-15`, following DomusMind main
`a3a7b3004c65b05cb65a1ec3fe7f17ec418e86a7`. DomusMind expands its own UTC
lookup and filters the household-local window. Herd keeps its response filter
at the local-day bounds. The strict gateway fixture checks the Madrid date
and offset, with UTC covered by the existing transport case. The
[selected-child gateway tests](../../../tests/test_domusmind_agenda.py) also
exercise adjacent-day rows, DST transitions, date authority and revocation.

Run the focused fixtures from a built checkout, then run the repository gate.

```bash
dotnet build Herd.slnx --disable-build-servers -m:1 --nologo
env -u TMPDIR PYTHONPATH=tests python3 -m unittest -q \
  test_domusmind_agenda test_domusmind_callback test_domusmind_enrollment \
  test_private_agenda_contract test_private_shepherd_pilot
./run/check.sh
```

The selected-child MCP grant authenticates the read. The live contract still
needs the channel proof, result reference, attempt correlation and fresh
delivery decision. Agree transport and versioning, service audience, expiry,
projection revision and incomplete/truncated response semantics. The fixture
exchanges these proposed operations in memory and leaves the MCP resource
limited to its existing tools. Connected qualification requires successful
`#401` group Agenda and `#387` named-grant evidence plus explicit owner
authorization. ADR 014 remains proposed and the ProductShape change remains a
draft.

### Deferred sequences

The following three sequences are independent proposals. Each needs its own
product acceptance and release criteria before delivery. The family group
sequences need an accepted group disclosure contract and a decision on receiver
ownership. Attachment upload and indexing have separate owners, permissions
and acceptance.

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
inventing a duration. Acceptance requires one draft per invocation, an authenticated Inbox
confirmation that preserves participant and optional end time, and retrieval
by another authorized member under current group disclosure. Preserve correct
explicit multiday dates and keep ambiguous requests pending.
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
audiences and credentials stay outside the specialist. Acceptance requires
confirmed sessions with organizer citations, separately approved destination and
publication authority, and duplicate and uncertain delivery handling.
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
assessment. Home Assistant retains control of automation. Acceptance requires
the intersection of Herd source grants and each current recipient's permission
for the sensor categories, with freshness and explicit partial coverage. Treat
infrastructure reads as separately authorized and verify audience changes
before publication.
[Shepherd reads](../05-building-block-view/shepherd-home-assistant-reads.md) ·
[Suricata sender](../../operations/telegram-notifications.md)

## Deferred increment: trigger control and existing jobs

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
| [Telegram agent requests](../../product/changes/active/chg-telegram-agent-requests/change.md) | Admit explicit requests and return an authorized reply or publication. Qualify one private bot and one scoped read first. Review each group operation separately. |
| [Managed triggers](../../product/changes/active/chg-managed-triggers/change.md) | Preview, run, schedule and pause supported jobs without changing source or delivery authority. Can start independently with read-only routines. |

The birthday workflow needs separate acceptance in the chosen family
application. For DomusMind, this means its own Product Change and a
cross-repository review of receiver ownership. The public talk search needs
an approved source contract. A general MCP registry, migration of all timers
and unattended external publication are unnecessary for proving the three
flows. Prepare delivery specs in OpenSpec after accepting the relevant product
scope. Production changes and live tests require separate authorization.
