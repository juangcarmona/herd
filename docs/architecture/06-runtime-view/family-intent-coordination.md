# Family intent coordination

## Candidate runtime boundary

The only Telegram receiver remains in DomusMind. It resolves the admitted message, actor, family, audience, allowed intent catalog and the household civil-day anchor. It supplies an opaque turn ID for correlation. Herd uses the approved loopback `qwen4-ninfer` profile to interpret one bounded utterance. The model sees the supported grammar and civil day. Credentials, authority and turn IDs stay outside the prompt.

Model JSON contains exactly `kind` and `arguments`. Strict parsing rejects unknown fields, duplicate keys, unsupported kinds and model-supplied tool invocations. `shopping.create` has `arguments.name`. `agenda.create` has `arguments.title`, ISO civil `arguments.date` and explicit `HH:mm` `arguments.time`. DomusMind resolves the self subject. Dates and times in write proposals must match the admitted utterance and day anchor. An ambiguous time can return locally rendered Spanish choices. The planner supplies no inferred duration, destination or effect.

## Candidate transport

The [v0.1 fixture](../../../tests/fixtures/herd-family-intent-v0.1.json) defines the original optional `POST /family/v1/plan-intent` contract for `shopping.create` and `agenda.create`. `documentAnswers.enableIntentPlanning` defaults to false. With explicit opt-in, the dedicated mTLS listener requires the exact existing document machine grant for the requested household and Telegram-group audience. It rejects personal bindings and rechecks admission before broker dispatch and before response. The synthesis and document-answer routes keep their contracts.

The [v0.2 Shopping fixture](../../../tests/fixtures/shopping-workflow-contract.json) adds `shopping.add` and `shopping.purchase` when the caller's allowlist includes them. Add accepts up to five separate named products and copies explicitly stated quantities and notes. Purchase proposes the desired purchased state `true` for named existing products. The request's optional `hasCurrentShoppingList` flag permits a proposal with `listName: null`. DomusMind alone resolves the current list and product IDs. It rechecks permissions, presents the actual batch for confirmation and reports the owning command's result. The route echoes the caller's protocol and rejects the new kinds and context flag on v0.1.

The planner uses the existing Shepherd broker, run ledger and workload allowance. It bounds body size, expiry and output. Its own durable replay file retains only the turn ID and expiry. A repeated turn returns `409` without a cached proposal. Results are proposed, clarify, unsupported or unavailable with the caller's turn ID. Clarification includes a reason and optional choices. DomusMind renders Spanish copy, owns the durable continuation and pins any later domain command to the original turn. Operator Pack history and telemetry carry no utterance or proposal. The candidate contains no domain command adapter.

## Ownership and reuse

DomusMind uses its owning list and point-Plan commands for admitted proposals. The Shopping candidate reuses the owning item-add command and explicit purchased-state setter. DomusMind owns the combined household-write disclosure and confirmation for those operations. Legacy item consent remains independent. Keep business validation and authenticated result links with DomusMind.

Existing Agenda MCP `agenda_get` reads an inclusive civil-date range with its own authenticated grant. Its selected-child permission and lack of an executable household write contract prevent using it as a family Telegram shortcut. DomusMind owns member grouping and actual overlap checks. A clothing reminder covering a day is not a timed reservation. The list catalog includes empty active lists. Items, missing data and denial are distinct. Houses come from property Assets.

The running operational Shepherd catalog requests `homeassistant.sensors.find` and `homeassistant.state.read` with the required Home Assistant skill. The typed grant and connection are present for `node-home`, which represents Paracuellos. `node-almorox` has legacy cached access and lacks the equivalent typed connection in the observed runtime. The family document service has no Home Assistant grant. Site and exact room assignment must be established through the admitted source. A current living-room state was not verified through a model-free operator path.

Document meal intent resolves the household day and uses authorized Documents evidence. The reported indexing incident recovered usable text only for page 3 of 15. Pending, failed or partial processing can explain missing evidence. A menu can establish what was planned, while consumption needs independent evidence.
