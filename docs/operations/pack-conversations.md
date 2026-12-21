# Continuing conversations with the pack

The shared Herd workspace opens at `/operator/pack`, with Conversations as its
primary view and Owl as the default interlocutor. Agents, Activity and Settings
use the same navigation, appearance and text preferences. The mobile menu keeps
navigation and history out of the conversation's first screen. UI-owned text is
English; retained conversations, source results and instructions keep their content.

The workspace uses the existing private LAN listener and shares history among
trusted operators. It does not provide per-user confidentiality. Installing the
source or adding Owl does not activate pack conversations or grant source access.
When pack is disabled, the workspace still offers agent information, existing
request history and settings, with messaging explicitly unavailable.

## Navigation and retained state

The fragment records the view and selected identifier, for example
`#view=chat&thread=<id>`, `#view=agents&agent=shepherd`,
`#view=activity&task=<id>` and `#view=settings`. Reload and browser Back/Forward
restore those selections. Old `/operator/requests`, `?agent=`, `?new=1`, `#task=`
and `#investigation=` bookmarks resolve into this workspace. Visiting an old record
only reads it; it does not rerun or import it into conversation context.

New conversation messages use the existing pack protocol, including an explicit
specialist recipient. Conversation drafts stay in the page while switching views
or threads. Advanced definition editors mount once and retain unsaved edits while
hidden; opening a different definition still checks for unsaved changes. These
in-page drafts are not a durable recovery guarantee after a browser close.

Activity preserves independent queries and Hawk–Spider investigations as separate
record types. The advanced network investigation composer is collapsed initially.
Source/model details and routine creation are also disclosed on request. Busy-send
controls appear only for active work. Connections live under Settings; actual
provider authorization, source verification and revocation remain distinct actions.

Agent details read their configured scope and, on request, retained execution
metrics through `/operator/agents/{name}/telemetry`. The operator transport may
read only registered agent metadata; agent socket callers cannot use this route.
No proxy runs a tool, model call or arbitrary request under a chosen agent identity.
Existing AgentHost ports and APIs remain available for independent-query diagnostics.

## Configure the operator-owned runtime

Use the current private runtime and catalog; preserve every existing identity, grant, source connection and inference profile. Configure an Owl deployment with its own UID/port and source definition. A new approved baseline Owl uses reserved port 17647 and a verified free container slot UID from 62100–62115 (the current prepared allocation is 62102); do not collide with an existing managed allocation. Enable `pack` with a configured `firstResponder`, an explicit `grants` array and, for routines, an explicit `timeZone` and `routinesEnabled`. A sender/recipient pair is separate from the sender's manifest request and exact principal grant for `agents.consult/bastion/specialists`. A specialist keeps its own source grants. Questions require the independent tuple `operator.questions.ask/bastion/conversations` and the corresponding manifest request. No manifest grants itself permission.

The gateway queues work and each authenticated intended recipient claims its own execution. A thread has ordered public messages, durable questions and explicit context. Follow-ups include bounded whole exchanges; omitted exchanges are counted and stored answers remain intact. Reset context excludes earlier exchanges without deleting them. Queued work has not started; an interrupted active claim is uncertain and is not replayed. A checkpointed question remains answerable after restart. Waiting for a person or specialist does not hold inference admission.

Stop cancels the selected task and its children. Queue keeps a separate message behind earlier active work in that thread. Steer records a correction that the current speaker consumes after its model step and before committing the final answer; it does not interrupt an upstream token stream. A question parked for a choice is answered through its choices or free-text answer, not by steering an inactive model.

## Household connections from the mobile browser

The Connections panel distinguishes a configured source, credential presence, the last actual source verification and revocation. A saved credential alone is never shown as current readiness. Provider authorization and source verification remain separate operations.

For HA browser authorization, configure the fixed source root, permitted sensor set, `tokenEnvironment: null` and an absolute private `credentialFile`. Open the operator interface over the trusted LAN/VPN. The Authorize button sends the person to HA; the password stays there, the callback is bound to an HttpOnly browser cookie and one-use expiring state, and the gateway writes the returned credential privately. The receiver uses the configured private operator root as its client ID and returns to the conversation. Framework request URLs and callback tracing are disabled so codes are not logged. The installed HA contract does not enforce PKCE; this flow follows the existing trusted private HTTP transport contract, not public-web suitability. No public listener or certificate bypass is introduced.

There is no separate Herd account sign-in in this operator workspace. Use Connections → Authorize in Home Assistant from the browser; enter credentials only on the provider's page. A completed browser login does not itself verify a sensor reading.

HA grants the signed-in account's permissions. Herd independently permits only the configured sensor set and exact read grants. The gateway accepts the OAuth credential locally for 30 days, renews access tokens privately and serializes enrollment, renewal and revocation for the same credential path. An explicit Verify button reads one permitted state only when Shepherd's effective read request and grant are present; it does not certify room registry access or a real-model answer. Revoke asks HA to revoke the refresh token and removes the private file only after acknowledgment. If acknowledgment fails, recovery material is retained. Typed household read receipts retain no source payload and refuse replay with an explicit fresh-authorization requirement, so a saved idempotent result cannot resurrect a reading after withdrawal. A fresh actual Shepherd read after revocation remains a separate acceptance check.

DomusMind status retains its own HTTPS, selected-child consent, authoritative timezone and delegated scope gates. Its explicit verification checks the authorized child directory and does not certify an agenda answer. Use the existing [supervised DomusMind enrollment](shepherd-domusmind.md) until those real prerequisites and browser consent are established. HouseholdWrites remains disabled. Never introduce a public fake household, credential or consent record to make an availability indicator pass.

## Confirmed read-only routines

A routine belongs to a conversation and requires an explicit selected specialist, daily local time, weekdays, configured timezone and human confirmation. Only read-only specialists are eligible. New routines have no implicit device-write or consultation authority. Creation/resume skips already elapsed slots, each due local slot is claimed once, spring gaps advance to the first valid minute and autumn repeats choose the first occurrence. Manual Run now is an explicit separate occurrence and is idempotent by its request key. Pause affects future occurrences; delete waits for active work to end and preserves conversation evidence.

A routine reports news, no news or unavailable through a structured tool. The gateway records actual source outcomes: no read or any unavailable read prevents a no-news success. Missing reporting also remains unavailable. Three failed/unavailable occurrences pause the routine. News and failure outcomes appear in the conversation; this increment does not silently pair an external messaging destination. No routine is created merely by deploying this package.

## Qualification and rollback

`./run/check.sh` includes the native pack state machine and owned process/MAF/browser-authorization API journeys. These do not contact the real house or GPU. `python3 run/verify_pack_browser.py` renders the owned loopback journey with the installed Puppeteer browser (or `PUPPETEER_EXECUTABLE_PATH`). `python3 run/verify_pack.py` qualifies two actual isolated UIDs, clarification/restart, typed reads, provider withdrawal and repeated routine source failures. Its separate explicit `--real-model` mode uses the existing local Qwen4 endpoint, at most six upstream requests and only the owned HA fixture; it does not read the house or change the model service. Keep browser rendering, isolated multi-agent containers, bounded real-model smoke, exact-head CI, independent review, merge, exact-merge CI and actual local deployment as separate evidence. Preserve the previous tested source/image/catalog, current private runtime and consistent gateway state backup before supervised promotion. An older gateway rejects new pack configuration; rollback restores its matching runtime and preserves the new conversation evidence separately rather than retrying uncertain work.

The optional `python3 run/verify_pack.py --real-model --missing-credential` case checks the authorization diagnosis with zero provider requests. Inspect the retained private Owl and Shepherd answers as well as the machine assertions; an authorization keyword alone cannot establish the answer's meaning. The [2026-12-15 delivery checkpoint](pack-delivery-2026-12-15.md) separates these checks from actual deployment and household access.

## Live response and cycle timeline

Active pack conversations subscribe to read-only operator SSE snapshots. Public
provider text can appear before the final answer is committed. Compact cycles
identify the actual agent and show observed source events; opening a cycle reveals
its supporting activity. Interim text is not a completed answer. Private model
reasoning and tool arguments are not shown or sent to shared telemetry.

The gateway selects upstream streaming only for an authenticated active pack run,
then returns the established complete JSON response to MAF. Providers that return
ordinary JSON remain compatible, but cannot supply early text. No model-server
change or new source grant is needed. A stream ended before its terminal choice
and DONE is incomplete; ambiguous computation retains inference quarantine.

The preview retains at most 128 recent cycles globally and 65,536 characters per
cycle. Clipped previews are labelled; retained completed answers are not shortened
by this limit. Restart preserves saved partial text as interrupted and does not
replay the execution. SSE subscriptions are capped at sixteen, with heartbeat and
an eight MiB snapshot ceiling; larger histories use saved-progress refresh.

Closing a browser tab or reconnecting its event feed does not cancel the model or
start another request. Use the existing explicit stop control for cancellation;
its upstream uncertainty rules still apply. Steering remains applied at the
existing post-model boundary. Automatic scrolling follows only when the operator
was already reading at the bottom, and reduced motion disables the live cursor
animation.

Source qualification uses `python3 run/verify_live_browser.py` with an owned
provider and real MAF. Its early-text gate, fragmented clarification, two cycles,
reload and responsive checks consume no real inference. Real-model acceptance and
local runtime promotion require their own bounded, revision-bound record.
