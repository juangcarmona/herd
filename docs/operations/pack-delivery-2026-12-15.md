# Pack delivery checkpoint, 2026-12-15

[Epic #29](https://github.com/juangcarmona/herd/issues/29) delivers a continuing conversation with Owl, authorized specialist consultation, resumable questions, progress and steering, household connection status and confirmed read-only routines. The owner approved implementation and local delivery. ProductShape owns the applied product change; OpenSpec records the completed delivery and ArcShape describes its boundaries.

Open [Herd](http://192.168.0.3:17640/) over the home LAN/VPN. The root opens `/operator/pack`; `/operator/requests` retains definitions and individual requests. This remains a shared trusted-operator workspace. Text sizes include 125% and 200%, with mobile light and dark layouts.

## Review, CI and merge

These are separate observations, rather than evidence inferred from an open or merged PR.

| Stage | Revision and evidence |
|---|---|
| HA skill dependency | [PR #28](https://github.com/juangcarmona/herd/pull/28), independently reviewed at `02976c3f5b87adbf1106ab4df38247dd50712ced`, merged as `4a075f83787cce1ec6a5811e391da83fa0f99e96`; [merge CI passed](https://github.com/juangcarmona/herd/actions/runs/49435206149). |
| Pack implementation review | [PR #36](https://github.com/juangcarmona/herd/pull/36), final independently reviewed head `52977519b93a69eef42a37f06042c92a9e3adf0c`; [head CI passed](https://github.com/juangcarmona/herd/actions/runs/49437323961). |
| Pack merge | `4dcda6708e1400aec026f4668ab59a5e7d34c48d`; [exact merge CI passed](https://github.com/juangcarmona/herd/actions/runs/49438545252). |
| Authorization correction review | [PR #37](https://github.com/juangcarmona/herd/pull/37), independently reviewed at `0a6f76eaae930d95de9c2737d56103553fbbb8fe`; [head CI passed](https://github.com/juangcarmona/herd/actions/runs/49441591444). |
| Corrected merge | `c20a9ef53a1153260aedbe3616bd1247a79b5447`; [exact merge CI passed](https://github.com/juangcarmona/herd/actions/runs/49442539471). Its source tree matches the reviewed head. |

Review found and resolved queued future-context leakage, a fast clarification-resume race, stale execution deadlines, oversized steering/answer transport and legacy-link handling. Live qualification then found that agents confused gateway admission with provider authorization. The adapter now explicitly diagnoses missing credentials, REST/WebSocket rejection and revoked refresh grants. A provider outage stays a source failure. The required HA skill explains the distinction. CI also rebuilds the legacy operator bundle and rejects drift from its reviewed source.

The complete local gate on the corrected head passed: 156 compatibility, 147 platform, 94 collaboration and 46 pack assertions, 56 collector tests and 164 Python tests, plus product, architecture, delivery-spec, secret, factory and pinned-skill checks. CI additionally passed the owned Hawk–Spider browser journey, pack browser journey and isolated Owl–Shepherd/routine journey. These use owned fixtures, not the house.

## Observed local deployment

The corrected merge `c20a9ef53a1153260aedbe3616bd1247a79b5447` was built in a clean detached checkout and actually promoted to the existing Herd Aspire user service. Seven readiness endpoints returned 200. All seven containers matched the immutable image and AgentHost binary below; both published assembly versions contain that source revision. Current and future deployment receipts are also recorded on the [epic](https://github.com/juangcarmona/herd/issues/29).

| Artifact | Verified identity |
|---|---|
| Container image | `herd-agent:pack-main-c20a9ef5` / `sha256:8e431dc44fb099577f40f2c3539baf625c56418c5833a853b5b9d68885315334` |
| AgentHost assembly SHA256 | `d6158447e59dde003378f12002feab078756d7479be0ac970fe062faf6a4942f` |
| Gateway assembly SHA256 | `aa09dbc019b075246416cb72b375bc9b2d3062886edb81b8e30b90444cb8f8ec` |
| Compiled legacy operator bundle SHA256 | `e8f813ae074bc7eca0e0daa986986115d4f0078e5d76acba23107ca74b5d8e01` |

The existing conversation retained all seven messages and both participant turns across promotion. Deployed browser checks passed at mobile 125% and 200%, light and dark, without horizontal overflow or script errors. The actual Connections panel showed the missing authorization and its provider button. No provider sign-in was attempted by the browser qualifier.

The model service was not restarted or reconfigured; its PID remained unchanged. Existing agent volumes, operator definitions and drafts were preserved. No production routine was created and no unrelated worker was activated.

## Model acceptance and actual source access

An explicit owned-fixture Qwen4 journey passed within six upstream requests, including a fresh authorization denial after withdrawal. A separate missing-credential case used four requests and zero provider requests; both retained answers were manually checked for the correct meaning. The keyword assertion alone is insufficient for semantic acceptance.

The deployed Owl → Shepherd check completed five measured model requests, including a real clarification and answer. Shepherd attempted its authorized lookup and both participants correctly reported that provider authorization was missing. No temperature was invented and no saved measurement was substituted. That diagnosis is not a successful household reading. A further wording correction gives Owl the actual operator context: Herd has no separate account sign-in, and returning from provider login does not itself verify a sensor read.

Home Assistant still requires the person to use Connections → Authorize in Home Assistant and complete the provider's sign-in. Credentials belong on that page, never in chat. DomusMind still requires its real private HTTPS and adult-selected authorization prerequisites. HouseholdWrites remains disabled. No actual household reading or revocation is certified here; [DomusMind #387](https://github.com/juangcarmona/domusmind/issues/387) stays open until its fresh real reading and revocation checks succeed.

## Recovery

Private recovery material includes the previous source/image/runtime/catalog, the prior pack override and a consistent gateway-state copy taken after stopping Herd. The prepared rollback script was syntax checked, not executed against the live deployment. It stops Herd, preserves new conversation evidence, restores the matching previous runtime through its retained override and restarts only Herd. It leaves inference and provider credentials intact. The original `071134250e0a942b9c3ffb3944556eaeb22d1337` baseline and the intermediate `4dcda6708e1400aec026f4668ab59a5e7d34c48d` pack deployment remain available privately. Follow the [pack runbook](pack-conversations.md#qualification-and-rollback); do not point an older gateway at the new pack configuration or replay uncertain work automatically.
