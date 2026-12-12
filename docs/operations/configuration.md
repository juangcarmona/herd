# Configuration and capability reference

`HERD_RUNTIME_CONFIG` points to an operator-owned JSON file matching
`RuntimeConfig` in `src/Herd.Contracts/Contracts.cs`. Unknown fields and duplicate
keys are rejected. Missing policy prevents startup. Only the real `local` profile
is supported in this release; endpoint/model come from configuration. HTTP is
allowed only on loopback; other endpoints require HTTPS. Redirects/proxies are
not followed by the broker. An optional `apiKeyEnvironment` names a broker-only
environment variable. Never put credential values in manifests or examples.

The example contains the actual existing non-secret local endpoint/model and
placeholder dedicated UIDs. It is not install-ready. Resolve `id -u herd-suricata`
and the other accounts after operator installation; use unique UIDs. Agent name
and kind derive from kernel SO_PEERCRED mapping, never a request field. Paths are
absolute and immutable to agents. State must be a dedicated private directory.

`agents/<name>/agent.json` uses `herd/v1`, explicit logical nodes, requested
capabilities, profile, instructions file, schedule and budgets. JSON is the
canonical manifest format; no YAML parser dependency is needed. Limits: one active
run per identity, 6 tools, 4 model iterations, 120 seconds, 12 runs/hour, 48,000
input bytes and 1,000 output tokens/request by default; 200,000 conservative token
reservations/run. Transport retries are disabled in AgentHost. The broker retries
only 429/503 at most once with exponential delay. Each retry remains inside the
run deadline and occupied admission slot. Token reservations use input bytes plus
maximum output; actual provider usage is tracked separately when supplied.

Policy contains exact `capability`, `node`, `resource`, `approvalRequired` tuples.
There are no wildcard grants. Requested capability, manifest node and independent
grant must all agree. Sixty requests/minute per kernel UID, no rate-limit queue;
32 concurrent HTTP connections; 256 KiB maximum request body. Per-agent admission
allows one queued/active model request. The broker defaults to one active inference
and eight pending requests across all AgentHost processes. Priority is fixed by
operator identity (Suricata health first) and aging prevents starvation. NInfer's
separate concurrency 3 remains unchanged and may serve other applications.

| Capability | Resource | Adapter and constraints |
|---|---|---|
| system.health.read / system.resources.read | host | Local load, memory, CPU counters and retained snapshot collector |
| services.status.read | services | Retained fixed runner-service status probe |
| containers.status.read | containers | Retained fixed Docker status probe; unknown without access |
| network.routes.read / vpn.status.read | network | Local interface/routes snapshot or exact-node cached observer routes; no privileged WG keys |
| network.topology.read | network | Configured household map file, exact site projection, excludes cameras |
| network.discovery.run | operator target ID | Retained allowlisted connected private /24 probe; no default grant |
| vpn.configuration.propose | network | Read routes and produce proposal data; no writes |
| homeassistant.entities.read / climate.status.read | entities | Zigbee projection from existing household observations; cache timestamps retained |
| homeassistant.sensors.find | entities | Opt-in Home Assistant API lookup by room and property; exact node grant and configured entity scope |
| homeassistant.state.read | entities | Opt-in state of one explicitly permitted sensor entity; exact node/entity checks before source access |
| simulation.incident.resolve | incident on simulation | Test-only synthetic state transition with precondition and verification |

`observationFile` defaults null: Hawk/Shepherd return unknown rather than inventing
an integration. Point it to an approved existing map or a separately maintained
read-only copy. Site mapping retains the legacy `home-a`/`home-b` identifiers.
No camera images, device names, Wi-Fi passwords or HA tokens are sent to the model
by the new read-map adapter. `discoveryConfig` defaults null; enabling discovery
also requires a reviewed exact target grant. The collector revalidates the live
connected interface and route before sending packets. A name from model output
cannot become a filename, network, shell command or executable.

[Focused Home Assistant API reads](home-assistant-api.md) are a separate opt-in
adapter. Their bounded results include permitted display names, effective areas
and entity IDs so Shepherd can resolve room questions. An optional `homeAssistant`
dictionary supplies fixed node connections, broker-only credential environment
references and explicit sensor entity sets; it does not grant capabilities.

Capability requests contain execution/correlation IDs, exact target, typed JSON
arguments, idempotency key, deadline and evidence references. Legacy read operations
accept no arguments. Focused Home Assistant reads accept only their typed room/property
or entity-ID arguments. Simulation accepts only `expectedState: open`. Arguments with unknown
fields are rejected. Request reservations persist before adapters run; ambiguous
operations after a crash return an indeterminate failure and are not rerun.

State files contain run counters, actual/reserved tokens, replay receipts, bounded
edge observations, registration and audit metadata. Runs retain 24 hours; receipt
and batch capacity is 8,192 and requires explicit operator rotation when full. This
fails closed instead of silently forgetting deduplication. No policy hot reload,
agent-writable grants, arbitrary endpoints or unrestricted command capabilities exist.

Run one approved gateway/state directory for all production AgentHosts. The state lock rejects a second owner. Separate development fixtures are for qualification and must not be used as parallel brokers to bypass the shared production admission limit.

During coexistence, the original compatibility application/daily watcher still uses its direct inference API. Its traffic is outside the new AgentHost broker budget, alongside other existing applications. Do not start another legacy copy or describe the new concurrency-one limit as GPU-wide admission.
