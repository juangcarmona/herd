# Family intent coordination

## Candidate runtime boundary

The only Telegram receiver remains in DomusMind. It resolves the admitted message, actor, family, audience, allowed intent catalog and the household civil-day anchor. It supplies an opaque turn ID for correlation. Herd uses the approved loopback `qwen4-ninfer` profile to interpret one bounded utterance. The model sees the supported grammar and civil day. Credentials, authority and turn IDs stay outside the prompt.

Model JSON contains exactly `kind` and `arguments`. Strict parsing rejects unknown fields, duplicate keys, unsupported kinds and model-supplied tool invocations. `shopping.create` has `arguments.name`. `agenda.create` has `arguments.title`, ISO civil `arguments.date` and explicit `HH:mm` `arguments.time`. DomusMind resolves the self subject. Dates and times in write proposals must match the admitted utterance and day anchor. An ambiguous time can return locally rendered Spanish choices. The planner supplies no inferred duration, destination or effect.

The in-process planner calls an injected completion compatible with the existing broker payload. It has no endpoint or command adapter. A connected consumer must use the existing bounded admission and ledger, enforce the completion byte limit as it reads, and keep sensitive content out of prompts stored in logs or traces. The planner returns a proposal, clarification, unsupported or unavailable with the caller's turn ID. It cannot mark a command executed. Interpretation may repeat, so the caller must pin a turn and prevent duplicate domain execution using the existing transaction and ingress replay rules.

## Ownership and reuse

DomusMind can use `CreateListRequest` and `CreateListCommand` with the server-selected Shopping kind, and `ScheduleEventRequest` and `ScheduleEventCommand` with a server-selected participant. A timed point event can omit both end fields. Existing Inbox proposal confirmation and the Telegram shopping-item confirmation apply. Direct execution for complete reversible requests and one household-write policy are proposals. Keep business validation and authenticated result links with DomusMind.

Existing Agenda MCP `agenda_get` reads an inclusive civil-date range with its own authenticated grant. Its selected-child permission and lack of an executable household write contract prevent using it as a family Telegram shortcut. DomusMind owns member grouping and actual overlap checks. A clothing reminder covering a day is not a timed reservation. The list catalog includes empty active lists. Items, missing data and denial are distinct. Houses come from property Assets.

The running operational Shepherd catalog requests `homeassistant.sensors.find` and `homeassistant.state.read` with the required Home Assistant skill. The typed grant and connection are present for `node-home`, which represents Paracuellos. `node-almorox` has legacy cached access and lacks the equivalent typed connection in the observed runtime. The family document service has no Home Assistant grant. Site and exact room assignment must be established through the admitted source. A current living-room state was not verified through a model-free operator path.

Document meal intent resolves the household day and uses authorized Documents evidence. The reported indexing incident recovered usable text only for page 3 of 15. Pending, failed or partial processing can explain missing evidence. A menu can establish what was planned, while consumption needs independent evidence.
