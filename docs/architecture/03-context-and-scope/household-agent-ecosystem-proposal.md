---
title: Household agent ecosystem proposal
description: Proposed C4 boundaries and incremental journeys connecting the pack, Telegram, household applications and local automation.
---

# Household agent ecosystem proposal

Status: proposal for owner review, 2026-12-15. This document records the requested direction; it does not apply Product Changes, supersede accepted ADRs, grant capabilities, activate jobs or authorize deployment. Existing product/architecture contracts remain authoritative. Diagrams show a target design, including capabilities that are not implemented.

## Recommendation and current evidence

Use one pack with several interfaces and independently owned source systems. Telegram handles quick requests, questions, progress and links; a private browser workspace handles sensitive missions, review, documents and generated activities. Keep Home Assistant responsible for device state and deterministic automation, DomusMind responsible for household records, and Herd responsible for agents, their missions, permissions and evidence.

The owner reports one existing Herd bot used in a personal conversation for recurring Dolphin output and in a family conversation. Treat those as distinct destinations with separate visibility and subscriptions. Preserve both during transition. Current Herd source documents send-only integrations; DomusMind has the accepted continuous receiver. Successful sending is not evidence that arbitrary inbound pack conversations work.

[DomusMind ADR-0014](https://github.com/juangcarmona/domusmind/blob/95e04978d26fb4130a2948e46e80a8f9d626ad00/docs/architecture/09-architecture-decisions/ADR-0014-own-telegram-polling-and-publications-in-domusmind.md) places the sole long poll, cursor, lease and household publication loop in DomusMind. Initially retain that transport owner and propose a narrow, authenticated bridge to Herd. Do not start a competing receiver or treat the existing operator HTTP interface as a remotely authenticated agent API. Broader private-chat/multi-destination routing and Telegram actions require Product Changes and an architecture amendment in the owning repositories before implementation. If that coupling proves burdensome, reassess extraction of transport with an explicit ADR; an extra service is not required initially.

Herd already has isolated agents, a trusted capability gateway, persistent pack conversations and confirmed read-only routines. Its current browser workspace trusts LAN operators and shares their history; it is not suitable for confidential per-person or child-facing missions without new authorization. The deployed HA integration exposes selected sensor reads, not cameras, heating or away-mode actions. Household writes and the proposed artifact publisher are not implemented by those read tools.

## C4 landscape, level 0

This landscape includes the principal systems, not processes or host placement.

![Proposed household system landscape](./diagrams/household-landscape.png)
<!-- arcshape-diagram-source: ./diagrams/household-landscape.archify.json -->

## C4 system context, level 1

Herd is one black box here, including its future node observers and isolated artifact preparation. Sources, authoritative applications, model providers and artifact hosting remain outside that boundary.

![Proposed Herd system context](./diagrams/household-context.png)
<!-- arcshape-diagram-source: ./diagrams/household-context.archify.json -->

The Telegram receiver is drawn outside Herd because accepted current ownership is DomusMind. The bridge conveys a verified originating person, destination, mission, requested capability and constrained reply context. Source systems independently authorize requests; the bridge does not turn a bot or a manager into a general service administrator.

## C4 containers, level 2

Containers describe executable applications and stores, not a requirement for separate microservices. Keep the existing .NET control plane and isolated AgentHost processes. Policy, source adapters, scheduling, audit and inference admission remain responsibilities inside the control-plane process until evidence justifies extraction.

![Proposed Herd containers](./diagrams/household-containers.png)
<!-- arcshape-diagram-source: ./diagrams/household-containers.archify.json -->

| Container or external system | Responsibility and status |
| --- | --- |
| Browser workspace | Existing served browser assets; per-user sessions, private missions and artifact review are proposed extensions |
| Herd control plane | Existing gateway, exact policy, ledger, source adapters and inference admission; proposed authenticated channel bridge, typed actions and publication admission remain inside this process |
| AgentHost processes | Existing isolated specialists; type, instance and execution stay distinct; a personality or skill confers no authority |
| Private durable state | Existing per-instance files/volumes and ledger; proposed per-person mission memory, source references and retained grants require scoped access and retention |
| Node observer services | Proposed remote deployment in [Herd #42](https://github.com/juangcarmona/herd/issues/42); deterministic collection, local enforcement and bounded operations, with Rust to assess and no Python observer runtime |
| Isolated artifact builder | Proposed temporary sandbox for a static educational page; no household credentials, unrestricted network, host shell or container daemon access |
| Private artifact hosting | Infrastructure-owned serving of approved immutable outputs on a separate origin, reachable through the chosen LAN/VPN policy; publishing is a dedicated capability |
| Identity provider | Proposed shared human sign-in; application permissions, node identity and emergency local administration remain independent |

## Channel and mission contract

Every request carries a verified person or service principal, source channel and exact audience, household where applicable, agent instance, mission, permitted resources, expiry and correlation identity. Authorization is enforced outside the model and again by authoritative adapters. Choosing an animal is routing, not permission.

Keep personal and family conversations separate. A group answer is limited to data shareable with its entire verified audience. A Telegram callback button must reauthorize its actual clicker and bind the exact current request; a forwarded message or earlier approval cannot expand authority. Link a private Telegram identity to a real application identity through an authenticated, one-use flow. No invented family members or borrowed human credentials.

One receiver owns updates for the existing bot, with durable deduplication and recovery. Existing senders can coexist during migration but must not race for inbound updates. Account for shared rate limits and distinguish generated, authorized, queued, sent and uncertain outcomes. Preserve current Dolphin/Cricket sends and each configured destination.

Start with ordinary messages, explicit addressing, confirmation/progress messages and normal HTTPS links. A child can request a practice page through Telegram and open the returned private link in a browser on the VPN; the hosting URL and identity provider must be reachable and normally trusted by that tablet. Telegram is not needed to render the page. Mini Apps are an optional later interface, not a first-slice dependency.

## Data boundary and memory

A mission has an enforced processing/disclosure policy. Local-only covers source downloads, OCR/vision, reasoning, memory, attachments, logs, backups and result publication. It rejects hosted fallback and external tools that would disclose content. Telegram is external cloud processing: a genuinely private idea starts in the private authenticated workspace, and neither its text nor its revealing title goes to Telegram. Camera snapshots sent to Telegram are an explicit external disclosure even if analysis is local.

The model broker resolves eligible local or paid providers only after data-policy filtering. Budgets cover model calls, wall time, queue occupancy and operator-configured paid spend; availability and actual usage remain measured facts. Local inference cannot imply zero latency or unlimited capacity, and an unavailable eligible provider yields unavailable rather than an undisclosed fallback.

Keep mission memory and instance memory access-controlled with source/date provenance, edit/delete controls and retention. Share through explicit artifacts or grants, not an unrestricted family memory pool. Start with existing durable state and explicit summaries; a vector database is not a prerequisite. Financial research such as a future Ant stays private and read-only initially, without brokerage credentials or transaction authority.

## Concrete journeys

| Journey | Execution and authoritative owner | First useful acceptance |
| --- | --- | --- |
| Talk to the pack | Existing bot receiver delegates an eligible request to Herd; Owl routes to independently authorized specialists | A linked person asks, receives a follow-up question and result in the original conversation; unauthorized person/destination and revoked access are denied; current notices still arrive |
| Practice homework | Herd prepares static content in the builder; a dedicated publisher places the approved artifact on private hosting | A child opens the right version from the actual tablet over VPN; generated code has a separate origin and cannot access household sessions, APIs or secrets; preview, expiry, unpublish and storage quotas work |
| Away mode | An authorized adult invokes a predefined HA script/scene with an explicit house and effect preview | HA reports the configured effects and partial failure honestly; retained safety settings and deterministic notifications work without inference |
| Motion event | HA or the existing camera system detects movement and applies configured notification rules; Herd optionally explains or correlates it | Alert routing works without a model; only permitted events/images reach permitted recipients; duplicates, cooldowns and delivery failures are visible |
| Heating season | HA owns setpoints, bounds, schedules, hysteresis, manual override and seasonal mode; Herd proposes or invokes reviewed configurations | The chosen routine survives Herd/model outage and reports its actual state. “Spring mode” means an explicit approved configuration, not disabling safety behavior |
| School menus | An agent downloads an authorized published menu, preserves the source and parses dates/meals; DomusMind owns children, meal records and dinner planning | Preview the selected month/source and corrections, approve import through DomusMind, then demonstrate idempotence and household/child boundaries |
| Shopping receipts | Local extraction produces draft purchase lines with quantity/unit/price confidence; an approved household data model owns reviewed purchases | Correct ambiguous lines and units; preserve originals and source dates; chart purchases separately from consumption and stock |

For school access, prefer an available API or stable authorized PDF/download. Use constrained browser automation only where necessary. WebMCP depends on actual website support; its name alone does not make the school accessible. Keep school credentials in the trusted connector, never the model or general agent filesystem. A downloaded page/PDF or receipt is untrusted data and cannot grant tools or override mission policy.

Current DomusMind product scope does not authorize agent-driven meal imports, receipt analytics or automatic household writes. Prepare focused Product Changes. Begin school-menu updates as a reviewable proposal; later recurring auto-apply needs separately approved source/month/children scope, correction and revocation semantics. Buying a litre of milk is evidence of a purchase, not proof it remains in the fridge; stock and consumption need their own observations.

## Runtime example and failure behavior

A person asks for the next school menu. The sole receiver validates the original update, linked sender and audience, records one request and submits a bounded mission to Herd. A trusted connector retrieves the permitted source; the chosen local model extracts a draft without gaining credentials. DomusMind receives a typed proposal after independent authorization, and the person reviews it through its authenticated UI. The result links to the source month and actual applied status.

If source dates, meals or identities are ambiguous, ask for clarification or retain a draft. If approval expires, do not apply. If the callback response is lost, reconcile the original operation before retrying. No database or domain writes go directly from a model. A later proposal to confirm new actions inside Telegram must explicitly amend today's authenticated-Inbox-only Telegram write boundary.

## Programme ownership and delivery order

Keep the programme tracker and journey matrix in Herd, using existing [#2](https://github.com/juangcarmona/herd/issues/2) for the broader evolution and [#42](https://github.com/juangcarmona/herd/issues/42) for node services. Do not create one issue per imagined animal. Each delivery belongs to its owning repository; the coordinating tracker links actual dependencies and records blocked/verified/deployed/accepted separately.

| Order | Bounded delivery | Owner and dependencies |
| --- | --- | --- |
| 1 | Existing bot to one authorized pack conversation; preserve the two owner-reported destinations and existing notices | Coordinated Herd/DomusMind Product Changes and authenticated bridge; reuse [DomusMind #391](https://github.com/juangcarmona/domusmind/issues/391) and [#401](https://github.com/juangcarmona/domusmind/issues/401), whose current household slice does not cover every pack request |
| 2 | Shared human identity and genuine per-person mission/source permissions before child-facing or confidential multi-user access | infra.homelab owns IdP/DNS/TLS; [DomusMind #281](https://github.com/juangcarmona/domusmind/issues/281) owns its adoption; Herd owns its session/mission boundary |
| 3 | One monthly school-menu draft and reviewed DomusMind import | Herd connector and proposed DomusMind meal-import contract; [#387](https://github.com/juangcarmona/domusmind/issues/387) remains narrow read-only agenda access, not an import grant |
| 4 | One static homework activity from request to private tablet link | Herd sandbox/publisher contract; infra.homelab private hosting; stage 2 identity and source isolation |
| 5 | One-host observer pilot, then one selected HA action such as away mode | Herd #42 and a separately reviewed HA capability/configuration; no blanket remote repair or camera access |
| 6 | Receipt extraction and reviewed purchase statistics | Focused household data/product definition before persistence or automatic updates |
| Later | Broader learning agents, private Ant and recurring writes | Add one tested journey and its grants at a time; no automatic trading or general browser/host administration |

Stages can be reordered by the owner after comparing actual dependencies; this table is a proposed sequence, not a dispatch instruction. Telegram read-only preparation does not wait for global identity migration, but real private or child-facing acceptance does require its identity boundary.

Use Lighthouse to deliver changes in each repository, and Lighthouse Control Center to inspect engineering evidence. Shared identity/network/service hosting stays in infra.homelab. Start with existing processes, state and direct typed interfaces; a message broker, Kubernetes or a new general platform repository has no demonstrated requirement.

## Placement, recovery and pending decisions

Keep stable household services on Node Home and local automation in each house. Bastion remains development and inference; a stable Herd release can move only after capacity, private authenticated inference reachability and recovery are verified. The current Qwen4 endpoint is loopback-only, so cross-host access is not an existing guarantee.

Test Herd, model, IdP, WAN and Node Home outages separately. Local HA automation and node observation continue independently, but private browsing, DNS, authentication or inference may still be unavailable. Define service placement, DNS redundancy and tested recovery from that dependency map; running two containers on Node Home is not host redundancy. Keep emergency administration outside shared SSO.

Before the first implementation, resolve the exact bot/destinations and current receiver handoff, the first linked adult journey, school-source access, tablet hostname/certificate reachability, which data may leave home, and one concrete HA action/rollback. Do not request tokens, passwords or household payloads in chat.

## Evidence and verification scope

This proposal is grounded in the existing [context](./README.md), [building blocks](../05-building-block-view/README.md), [pack contract](../../operations/pack-conversations.md), [Telegram sender](../../operations/telegram-notifications.md) and [node-runtime decision](../09-architecture-decisions/005-edge-runtime.md). External references: [Telegram updates](https://core.telegram.org/bots/api#getting-updates), [Mini Apps](https://core.telegram.org/bots/webapps), [HA automations](https://www.home-assistant.io/docs/automation/) and [WebMCP preview](https://developer.chrome.com/blog/webmcp-epp).

Architecture validation and diagram rendering can verify document structure, links and visual output. They cannot establish product acceptance, human identity, consent, live Telegram delivery, model availability, real sensor/action results or child-device acceptance.

Observed document checks: ArcShape validated all twelve canonical sections and 28 existing ProductShape citations; its existing product warnings remain. All three native diagram bundles passed freshness checks, their PNGs were inspected, and source secret scanning passed. A scoped proposal reader built in snapshot and interactive formats; browser checks covered desktop/mobile and light/dark without document overflow or script errors. The complete architecture reader remains blocked by pre-existing Mermaid fences: automatic conversion reports a missing native title in section 05, while explicit Mermaid rendering reports missing accessibility titles in existing diagrams. The scoped preview excludes baseline section bodies and does not qualify the complete reader or runtime.

