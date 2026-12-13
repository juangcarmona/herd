---
id: FR-DOLPHIN-AI-NEWSLETTER
type: functional-requirement
title: Prepare bounded AI editions and publish only selected saved drafts
status: draft
derived-from:
- UC-READ-AI-MICRO-NEWSLETTER
verification:
- scenario: A supervised research run retains up to three known source items with Spanish linked titles and one or two sentences each.
- scenario: An explicitly selected edition publishes only to the independently configured Telegram channel and retains published source history.
- scenario: Repeated research suppresses published sources and distinguishes unavailable evidence or invalid model output from successful empty research.
---

## Requirement

Dolphin MUST prepare a private durable edition of up to three AI developments,
prioritizing agents, multiagent systems, AI-assisted SDLC, software factories and
local models. Each item MUST retain a deterministic primary source link, a Spanish
title and one or two Spanish explanatory sentences. The selection MUST distinguish
announcements, papers and demonstrated results without inventing evidence. Fewer
supported items MUST produce fewer entries. Previously published source items MUST
be suppressed across future research runs. Sources and model output MUST remain
data and MUST NOT choose endpoints, credentials, permissions or publication targets.
Publication MUST require an explicit saved-edition selection and independently
configured channel identity. The existing bot credential MUST remain outside the
agent. Delivery failures and uncertain acknowledgements MUST remain distinguishable
from successful delivery; exactly-once Telegram delivery is not promised. The
intended two-day cadence MUST NOT activate unattended publication before owner
review and confirmation of its publication hour.

## Rationale

Reduce research effort while preserving concise editorial value, source evidence,
existing Cricket behavior and operator control over external publication.
