# Focused Home Assistant reads

The opt-in tools `FindHomeSensors` and `ReadHomeEntityState` let a specialist resolve
a room's permitted sensor and read its state through Home Assistant. The running
baseline is not reconfigured by adopting this source change. See the
[architecture](../architecture/05-building-block-view/shepherd-home-assistant-reads.md)
and [verification receipt](../engineering/shepherd-home-assistant-verification.md).

## Configure one connection and explicit scope

Merge an operator-owned fragment like this into the private runtime configuration;
this is an illustrative fragment, not a complete installable runtime document:

```json
{
  "homeAssistant": {
    "node-home": {
      "endpoint": "https://ha.example.invalid/",
      "tokenEnvironment": "HERD_HOME_A_HA_TOKEN",
      "entityIds": ["sensor.example_temperature", "sensor.example_humidity"]
    }
  }
}
```

The node is an existing logical house, never supplied as a URL by the model.
Use the actual fixed Home Assistant root URL and an explicit set of at most 64
permitted `sensor.*` entity IDs. No camera, binary-sensor or action domains are
included in this first slice. Duplicate/invalid IDs, credential references, root
URLs containing user information/query/fragment and plain HTTP to public addresses
or hostnames fail validation. HTTP is accepted only for literal loopback/RFC1918
addresses; use it only on an operator-trusted private transport. HTTPS uses normal
certificate verification. Redirects and proxies are disabled on both transports.

Provision a dedicated Home Assistant read credential through an operator-managed
private environment source. Supply the reference's value to the gateway process;
under Aspire, the AppHost forwards that named environment variable only to the
gateway. Agent container launchers clear inherited environment and receive no HA
credential. Missing credentials yield unavailable, with no credential discovery,
token minting or administrative recovery attempt. Never paste credentials into
agent definitions, prompts, source, issues, command arguments or this example.

For a supervised real-house qualification, the operator can stage a dedicated
credential from a private interactive terminal on Bastion:

```bash
python3 run/provision_home_assistant.py \
  --runtime /private/runtime.candidate.json --node node-home \
  --directory /private/new-ha-credential
```

Use the reviewed actual runtime candidate and a new private directory outside Git.
The hidden prompt accepts the credential without a command argument or chat
message. The helper verifies one configured sensor state, refuses redirects and
proxies, and writes a mode-0600 `gateway.env` plus a metadata-only receipt in a
mode-0700 directory. It does not certify registry access, a room question or physical
measurement freshness. It neither installs the environment file nor changes policy,
starts inference or restarts services. Promotion still follows the supervised
container runbook, with that environment source supplied to the gateway only.

The connection's entity set is a further operator scope boundary. The principal
still requires exact grants for each operation and node:

```json
[
  {"capability": "homeassistant.sensors.find", "node": "node-home", "resource": "entities"},
  {"capability": "homeassistant.state.read", "node": "node-home", "resource": "entities"}
]
```

Request the same two capabilities in Shepherd's private runtime definition. No
default manifest or live policy is changed by this increment. Existing cached
capabilities remain compatible. When the focused capabilities are requested,
AgentHost exposes their typed tools and suppresses generic legacy home-map reads;
other generic requested capabilities continue to work. A requested capability
does not itself authorize a source request.

## Authorize from a mobile browser

For a supervised private-network handoff, the operator runs:

```bash
python3 run/enroll_home_assistant.py \
  --runtime /private/runtime.candidate.json --node node-home \
  --directory /private/new-ha-oauth \
  --callback-root http://192.168.0.3:17648/
```

Use the actual private addresses and a new directory with an existing parent.
The operator gives the printed one-use invitation to the person authorizing HA.
It expires after at most 30 minutes. Open it in the same mobile browser used for
the entire login; continue to Home Assistant and return to the callback. HA owns
the login page and password. A browser cookie, state and exact callback origin
bind the handoff; codes, credentials and cookies are not logged. The listener
binds only the specified private address. Neither a public listener nor a public
HTTP endpoint is accepted. HTTPS is supported with `--certificate` and `--key`;
its certificate must already be trusted by the phone. HTTP is for an explicitly
trusted private LAN/VPN only, matching the existing adapter transport contract.

The flow was checked against the installed HA 2025.12.4 implementation: same-origin
client/callback URLs are accepted, `/auth/token` issues a refresh token and refresh
responses keep the original refresh token. That version does not enforce PKCE;
this helper does not claim PKCE protection. See the [official authentication API](https://contributors.home-assistant.io/core/internals/auth-api/).

HA authorizes the permissions of the signed-in account; its OAuth flow does not
provide a sensor-only scope. The page makes that clear before authorization.
Herd independently restricts actual agent operations to the configured sensor set
and exact grants. No service call or device actuation is enabled here.

An issued grant is saved as mode-0600 `tokens.json` under a new mode-0700 directory.
After one permitted REST state passes verification, the helper writes a separate
`runtime.candidate.json` with `tokenEnvironment: null` and an absolute
`credentialFile`. It never edits the input runtime, installs policy, starts models
or restarts services. If verification fails after issuance, the private issued
record remains so the session can be revoked; no candidate is produced. The receipt
does not certify room registry access or a Shepherd answer.

The gateway accepts exactly one credential source: the existing named environment
variable or this OAuth file. It checks private storage and binds the file to the
node, fixed HA root and exact entity set, with a local acceptance deadline of
30 days from enrollment. It renews expiring access tokens through that fixed HA
root, retains HA's refresh token and saves access renewal atomically. Credentials
are reloaded for every invocation; deletion, invalid binding, expired local grant
or a rejected refresh fails closed without falling back to the environment.

To withdraw access, revoke the session whose client URL matches this callback in
Home Assistant's profile/security sessions, or use its `/auth/revoke` endpoint
from a private operator tool. Remove the connection/grants from a promoted runtime
and delete the dedicated private credential directory after recording the result.
A fresh actual read must fail after revocation; owned fixture tests are not proof
of household revocation. Keep that evidence separate from enrollment and deployment.

## Behavior and limits

Ask which house and room when unclear. Discovery accepts the exact area name,
case-insensitively with Unicode normalization, and one measured property:
`temperature`, `humidity`, `battery` or `any`. Home Assistant's entity area overrides
its device area. Unassigned rooms remain unknown. Multiple sensors or duplicate
area names require clarification, not an arbitrary selection or average. A
standalone follow-up must identify the house and desired sensor; this feature
does not add conversation memory.

Lookup returns at most 20 matching permitted identities. Truncation and incomplete
source classification are explicit. Source registries are limited to 4,096 entries
and each response/message to 2 MiB; source work has a ten-second timeout within the
execution deadline. Source errors return unavailable rather than an empty success.

The state tool retrieves one allowed entity using the fixed REST state endpoint.
It returns value, unit, availability, retrieval time and source state timestamps
when supplied. `last_changed`, `last_updated` and `last_reported` are Home Assistant
state timestamps, not proof of a physical sensor measurement at those times.
Unknown physical sample time and missing units remain explicit. Source failures
never silently substitute an old household-cache number. No persistent duplicate
catalogue or semantic-memory service is required.

## Verification and promotion

`./run/check.sh` includes the owned synthetic API and real gateway/MAF journey.
No live Home Assistant credential or GPU is used by those tests. The default live
configuration, grants and agent manifests are preserved. A separately authorized
promotion provisions the actual credential/endpoint/entity scope, checks its
transport, follows the existing [container runbook](aspire-containers.md), and
repeats one bounded room question. Record source, image/package identity and actual
result separately from synthetic success; no new model-server operation is needed.

The [pack conversation interface](pack-conversations.md#household-connections-from-the-mobile-browser) also hosts HA authorization, explicit source verification and revocation on the existing private operator listener. The standalone bounded helper remains available for supervised staging.
