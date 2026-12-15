# Shepherd Home Assistant reads

Status: implementation candidate for the owner-approved and locally applied
[CHG-SHEPHERD-HOME-ASSISTANT-READS](../../product/changes/completed/chg-shepherd-home-assistant-reads/change.md).
The owner authorized local apply and implementation on 2026-12-12. The two tools
are opt-in; live connection configuration, grants and promotion remain separate.
The cited OpenSpec delivery change consumes the materialized product artifacts.

## Evidence and intended result

A bounded live Shepherd diagnostic on 2026-12-12 completed two model calls and
two successful capability reads. Each returned the same seven-device cached map
with zero display names, areas, entity IDs or individual measurement timestamps.
The retained observation source separately contained room assignments. The
adapter's projection, rather than a permission denial, prevented room resolution.
Raw prompts, responses, inventory and execution IDs remain in private operator
state; none is part of this proposal.

The operator should ask for the temperature in a named house and room, without
embedding an entity ID. Shepherd resolves the sensor, reads its state, and reports
identity, value, unit, availability and time semantics. Missing identity remains
unresolved; an old cached number does not become a current measurement.

## Responsibilities and flow

```mermaid
flowchart LR
  O[Operator question] --> S[Shepherd: choose focused read]
  S -->|Authenticated UDS, typed arguments| G[Gateway: grants, scope, budget]
  G --> H[Home Assistant adapter: fixed reads]
  H -->|Configured authenticated API| HA[Home Assistant: assignments and state]
  HA --> H
  H -->|Bounded matching evidence| G
  G --> S
```

AgentHost exposes the following two tools only when the authenticated runtime
definition requests their corresponding capabilities. Tool presence never supplies
a grant. Other specialists keep their existing tools. No generic URL, HTTP method,
WebSocket command, shell command or credential argument reaches the model.

| Tool | Capability / resource | Typed arguments | Result |
| --- | --- | --- | --- |
| `FindHomeSensors` | `homeassistant.sensors.find` / `entities` | Logical node, measurement, optional room | Permitted sensor catalog and effective areas, or a room-filtered match, ambiguity or unavailability |
| `ReadHomeEntityState` | `homeassistant.state.read` / `entities` | Logical node, exact entity ID | One permitted entity's state, unit, availability and source/retrieval timestamps |

Measurement values are `temperature`, `humidity`, `battery` or `any`. Room matching
uses normalized exact area names, not model
guesses or arbitrary regular expressions. Duplicate area names return ambiguity
when a room is selected. An omitted or null room lists only the configured sensor
scope, including unassigned sensors; multiple rooms are expected in that catalog.
Lookup returns at most 20 matches with explicit truncation; Shepherd refines the
query rather than assuming a truncated list proves absence. Sensor domain and
measured-property metadata determine eligibility; SONOFF branding is not required.

The gateway validates a strict argument shape for each new capability before
adapter dispatch. Unknown fields, invalid IDs, excessive strings and arbitrary
node/resource changes are denied or rejected without API access. Existing
capabilities retain their current argument contracts. Lookup and state reads use
different operations and payloads, avoiding the present duplicate full-map reads.

## Source mapping and bounded API access

The authenticated agent description includes caller-specific household source
metadata: configuration presence, effective read capabilities, permitted sensor
count and credential presence. It exposes no endpoint, credential path, token or
family/grant identifier. AgentHost reloads it before each run, so provider sign-in
does not need an agent restart. Unconfigured or ungranted typed sources are omitted
from that run's tools. The gateway still authorizes every actual invocation; a
credential's presence does not establish a successful source read.

Home Assistant remains authoritative for display names, registry relationships and
area assignments. Lookup joins entity, device and area registries. An entity's
explicit area takes precedence over its device area; no assignment means unknown.
Rooms are bound to an explicit logical house/node. A house is not inferred solely
from an area's display name or from another site's registry observations.

The adapter uses the authenticated WebSocket registry reads
`config/entity_registry/list`, `config/device_registry/list` and
`config/area_registry/list`. It reads current entity state using the fixed REST
path `/api/states/{entity_id}`. It obtains effective measurement classification
from source metadata; incomplete classification is explicit rather than guessed
from a MAC, brand or entity-ID substring. Device and entity references are stable
source identifiers, not local file paths.

An operator-provisioned connection binds a fixed Home Assistant endpoint and a
broker-only credential reference to each logical node, with an explicit permitted
sensor entity set. Exact principal grants and that entity scope are both required.
Discovery filters source records to the permitted set; guessed IDs and registry
device links cannot bypass it. A denied state read makes no Home Assistant request.
Missing connection configuration yields unavailable and cannot fall back to another
house. Configuration and credentials remain outside agent containers and Git.

Connections accept exactly one credential source: a named gateway environment
variable, or a private OAuth credential file. A supervised private browser handoff
uses Home Assistant's own authorization-code login and stages a separate runtime
candidate without activating it. The file binds the node, fixed endpoint and
exact sensor set; the gateway reloads it on every invocation, enforces its local
expiry and renews short-lived access through the fixed `/auth/token` endpoint.
HA issues account permissions, not a sensor-only OAuth scope; the independent
gateway grants and entity filter remain the agent authority. No token reaches an
agent. See the [mobile provisioning procedure](../../operations/home-assistant-api.md#authorize-from-a-mobile-browser)
for transport, revocation and failed-issuance recovery.

Requests have response-size, registry-count and deadline bounds, bounded concurrency
and cancellation. Endpoint selection is operator-owned; redirects, proxies and
model-selected hosts are prohibited. HTTPS uses normal certificate verification;
the actual endpoint and transport are checked before live promotion. No Home
Assistant upgrade, tunnel, certificate exception or credential issuance is implicit.
Authentication failure is explicit; it does not trigger credential discovery or
an administrative login attempt. Read payloads are untrusted evidence, never
system instructions. The adapter exposes no actions, writes, media or camera tools.

## Response semantics and efficiency

Lookup returns source entity ID, permitted logical house, source display name,
device ID when available, area ID/name and whether the area came from the entity
or device. Source provenance and retrieval time accompany the result. Unassigned
rooms, multiple matches, truncated results and source failure have distinct outcomes.

State reads return the entity ID, state, unit, availability, retrieval time and
source `last_changed`, `last_updated` and `last_reported` when supplied. These mark
Home Assistant state events; none is automatically a physical sample timestamp.
Unknown, unavailable, missing units and missing timestamps remain explicit.
There is no silent substitution from the legacy Zigbee cache.

No persistent duplicate catalogue, vector store, global transcript or framework
memory is required for this slice. Joins occur inside the trusted adapter and only
matching evidence enters the model context. Results may be reused within the same
bounded execution with their original timestamps; persistence and cross-run caching
would require an independently justified follow-up.

Shepherd's instructions will require house resolution, focused discovery, selection
of one unambiguous sensor, one state read and a concise supported answer. They will
forbid room inference from temperature or brand. Generic legacy cached-map tools
remain compatible for existing callers; promotion of Shepherd to the new tool set
is explicit and does not widen existing independent grants automatically.

## Acceptance and failure checks

The synthetic checks are implemented in tests/test_home_assistant.py. They use
owned loopback HTTP/WebSocket and fake inference with actual gateway/MAF processes.
Source names are verified to remain data and cannot expand scope; existing console
rendering tests own markup safety. Current results are recorded in the
[verification receipt](../../engineering/shepherd-home-assistant-verification.md).

| Scenario | Required observable outcome |
| --- | --- |
| Synthetic living-room temperature question with no entity ID in the prompt | Discovery identifies the assigned permitted sensor; state read answers with that sensor's value and provenance |
| Entity in study, parent device in living room | The entity is discoverable in the study, with entity-assignment provenance |
| Two sensors or duplicate area names | Ambiguity is explicit; no arbitrary first match or invented average |
| Missing area assignment | Unassigned remains unknown; names, branding and numeric values do not supply a room |
| Same room/entity names across logical houses | The granted node and entity set select the source; another house is neither queried nor exposed |
| Forged principal, missing grant or entity outside scope | Denial occurs before any source API request |
| Unknown arguments, invalid entity ID or attempted URL/path injection | Contract rejection with zero adapter requests |
| Credential missing, 401/403, bad TLS, 404, timeout, malformed/oversized registry or partial source failure | Explicit bounded unavailable/invalid-source result, not an empty successful lookup |
| Source returns unknown/unavailable and an older cache has a number | No old number is presented as current |
| Missing unit or physical sample time | No invented unit or sample time; state and retrieval times remain distinct |
| More than 20 permitted matches | Explicit truncation and refinement; bounded model-visible evidence |
| Source strings contain instructions or markup | Evidence retains its data role, cannot grant access, and is rendered safely by the existing console |
| Existing agents and old cached capabilities | Existing runtime, argument validation and compatibility checks continue to pass |

Use a loopback fake Home Assistant API for deterministic registry/authentication,
state, scope, cancellation and failure tests. Add a synthetic real-process MAF
journey which observes the two calls and verifies returned evidence, rather than
only checking prompt text. A separate bounded live read verifies the provisioned
connection and actual room mapping after the owner authorizes promotion. API tools,
fake-model journey, real-model behavior and operator acceptance remain distinct.

## Current handoff

1. Owner approval and explicit local ProductShape apply are recorded; nine artifacts are materialized.
2. The OpenSpec delivery change cites the current canonical artifacts.
3. Qualify and independently review the two tools, adapter, strict contracts and synthetic checks.
4. Provision the private endpoint, read credential and selected entity scope; review actual transport.
5. Promote the reviewed source only with explicit deployment authorization, then repeat the bounded living-room question.

The existing runtime continues to use its cached observations until this handoff is
completed. Aspire console access worked during diagnosis; its MCP trace and
structured-log calls failed with TLS errors. That observability issue is separate
and is not an implicit infrastructure change in this proposal.

## References

- [Home Assistant entity and device organization](https://www.home-assistant.io/docs/organizing/)
- [Home Assistant REST API](https://contributors.home-assistant.io/core/internals/rest-api/)
- [Home Assistant WebSocket API](https://contributors.home-assistant.io/core/internals/websocket-api/)
- [Entity registry implementation at the observed 2025.12.4 version](https://github.com/home-assistant/core/blob/2025.12.4/homeassistant/components/config/entity_registry.py)
- [Existing configuration and capability boundary](../../operations/configuration.md)
