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
