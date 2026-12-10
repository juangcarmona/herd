# Herd

Herd is the agent application and its flows, hosted for development by Aspire. Suri observes Bastion, Castor prepares local maintenance, Hawk covers network security observation, and Raven prepares remote repairs. All four currently run on Bastion. See [network inventory and permissions](NETWORK.md) for implemented scope and coverage gaps. This is an early prototype.

The Aspire AppHost starts a .NET service using Microsoft Agent Framework and a configured OpenAI-compatible Chat Completions endpoint. Configure `SURICATA_MODEL_URL`, `SURICATA_MODEL`, and optionally `SURICATA_MODEL_API_KEY` through the process environment. Do not commit local values. POST an `observations` string to `/inspect`: an Agent Framework sequential workflow runs Suri then Castor. That workflow proposes a next step without execution tools. The interactive agents use the same configured model, a shared startup inventory and [selected pinned skills](SKILLS.md). Conversations are not persistent shared memory.

The prototype emits OpenTelemetry traces if an OTLP exporter is configured. The endpoint has no authentication: bind it to a trusted local interface only. Do not expose it to the internet or place sensitive data in observations. Validate model output before using it. External alert delivery and autonomous repairs remain unimplemented.

Build with `dotnet build src/AppHost`; launch with `dotnet run --project src/AppHost` in an Aspire-compatible environment. The daily observer is described below. Reports contain host and container names and must remain private. The local systemd configuration is machine-specific and not committed here.

The [proposed future alert policy](SURICATA-ALERTS.md) is documented separately; alert delivery is not enabled by default.

## Daily observer: three tasks

Run `python3 src/collector/daily.py --config /private/path/observer.json`, using `src/collector/observer.example.json` as the explicit host configuration. Set `SURICATA_EXTRA_MOUNTS` to include additional model disks. The runner reuses the host snapshot collector and calls Qwen4 directly for each task; the interactive Suri/Castor workflow stays available separately.

1. **Bastion:** collect current filesystem, inode, GPU, container and runner observations, plus failed user service names. GPU memory is reported in MiB separately from utilization percent.
2. **CI:** inspect the latest 10 sampled runs per configured repository. Select at most one failure in the past 48 hours, considering the latest sampled run per workflow and branch. Read up to 20 jobs, retain at most two failed jobs and three check annotations per retained job. This is a bounded sample, not a complete CI inventory or proof of root cause. A newer sampled success or running attempt suppresses an older failure.
3. **Work preparation:** read one recently updated open issue per repository from the first five issue/PR results, excluding managed housekeeping and worker-report indexes. Include a bounded README excerpt with its blob SHA when available. Draft a first step and acceptance check. Selection is not a priority decision, implementation approval or proof that no PR already addresses it.

Repository full names and numeric IDs must match GitHub before reading task data. Access failures are recorded as unavailable and do not imply healthy CI or an empty backlog. Sources are untrusted data and never become commands. The runner only invokes fixed read-only host probes and GitHub GET endpoints; it does not change issues, post comments, dispatch workflows or invoke implementation agents.

Each batch has at most three local model calls, no retries, 1,000 output tokens per call, 24,000 evidence characters per task, and a 50-second inference client timeout. The configured model must be `qwen4-ninfer` at `http://127.0.0.1:12415`; there is no external provider fallback. Busy-model tasks are skipped explicitly. After a request error, remaining calls are skipped, since a client timeout does not prove server-side cancellation. A file lock prevents concurrent batches. The host timer runs once daily; manual starts also consume a bounded batch.

Timestamped JSON and text reports are private (mode 0600), with `latest.json` and `latest.txt` links. Measurements remain in a separate `facts` section. Generated hypotheses and suggested checks always require review: validating their JSON shape and evidence IDs does not establish semantic correctness. Unknown references, unexpected action fields and truncated responses are rejected; the raw output remains in the private JSON for inspection. Partial/rejected batches are saved and exit nonzero. No network notifications are sent.

Verify collectors with `python3 -m unittest discover -s src/collector -p 'test_*.py'`.

## Interactive agent testing

The service includes Microsoft Agent Framework DevUI at `/devui/`, with separately registered `suri`, `castor`, `hawk` and `raven` agents. The UI defaults to loopback access; the LAN development profile below enables direct access. All roles can query their registered identity, scoped inventory and implemented capabilities. Suri and Castor can invoke the fixed local host collector. Agents cannot execute repairs or retrieve credentials. Remote administration is not implemented. Selected skills load through native read-only skill tools; scripts are disabled. Interactive function invocation is capped at six iterations per run. The chat agents do not automatically share the scheduled workflow context. The `/inspect` endpoint remains the separate collector-driven sequential flow. Conversations and UI state are development state, not durable project memory.

Hawk and Raven can also call `GetNetworkSnapshot` to read passive local interface state, routes and cached neighbors. This produces discovery hints, without scanning or changing the authoritative map. It cannot establish complete network security or remote coverage. Interactive model calls allow at most 1,000 output tokens each, or 2,500 for Hawk's device reports.

Hawk additionally supports active discovery through `GetDiscoveryTargets` and `DiscoverNetwork`, using an operator-configured allowlist. Set `HERD_DISCOVERY_CONFIG` as described in [network permissions](NETWORK.md). Discovery probes a bounded connected LAN with ICMP and TCP ports 22, 80 and 443. Missing responses remain unknown. It does not enable remote administration or change the device inventory automatically.

All roles can execute diagnostic commands through `ListCommands` and `RunCommand`, with role-specific exact argv, host checks, time/output limits and private receipts. Hawk has network commands and scoped ping; Suri/Castor have host and user-service diagnostics. The runner does not provide a shell or repair authority. See [the command contract](NETWORK.md#diagnostic-command-execution).

For names, household sensors and changes, Hawk/Raven can read `GetObservedNetworkMap`; Hawk can request `RefreshNetworkMap`. Configure `HERD_OBSERVATION_CONFIG` using [the observer example](observers.example.json). A separate read-only collector persists local discovery, fixed SSH host metadata, Home Assistant registries, Zigbee cached measurements and bounded mDNS hints. Its optional five-minute timer makes no model calls. This provides durable observation history independently of development conversations. Source status, identity conflicts and missing coverage remain explicit; registrations and cached samples do not prove a device is online. See [the observer contract](NETWORK.md#persistent-household-observations).

Remote LAN presence can additionally use a [lightweight pinned ICMP collector](NETWORK.md#lightweight-active-remote-lan-presence): known-device checks every five minutes and a full sweep every fifteen, with one short-lived process, ten packets per second, no port scan and explicit CPU/memory bounds. Enrollment uses a separate restricted SSH key; preparing a candidate does not grant or activate access.

Run the new identity, permission, inventory and packaged skill checks with `dotnet run --project src/Herd.Tests`. Run `python3 run/verify_skills.py` to verify the complete pinned catalog. Neither command calls a model.

## LAN development profile

The AppHost accepts `ASPIRE_LAN_HOST`, `SURICATA_MODEL_URL`, and `SURICATA_MODEL`. Configure them in an untracked `src/AppHost/Properties/launchSettings.json` profile or in the shell. In the AppHost directory, `aspire run` starts the dashboard on HTTPS port 18888 and a separate LAN-bound development instance of the service on HTTP port 17632, including `/devui/`. The dashboard prints its authenticated login URL in the terminal. Trust the development certificate only in an appropriate development environment.

DevUI is a development interface; the LAN profile allows any reachable LAN client to use it without login. Restrict network access to trusted clients. Adding a new Aspire resource requires explicitly configuring and verifying its LAN endpoint. The background daily collector calls its configured model directly and does not require another Herd service instance.

Set `SURICATA_EXTRA_MOUNTS` to a colon-separated list of mount points to include additional disks in both the AppHost and the daily collector environment. Unmounted paths are reported as `not_mounted`, rather than mistakenly reporting the parent filesystem. The snapshot tool emits a `suri.GetInfrastructureSnapshot` trace without logging its contents. The agent listing API at `/v1/entities` reports registered tools; a registered tool is not proof that a particular response invoked it. Streaming Responses events include `function_call` and `function_call_output` items for a tool invocation.

The service-hosted DevUI currently reports trace retrieval unavailable and its Tools panel may remain empty even when streaming events include a tool call. The AppHost hosts one Herd agent service and links directly to its `/devui/`; it does not start a second DevUI aggregator. Trace export from the interactive service to the authenticated Aspire dashboard API has been verified, including agent and snapshot tool spans. This does not establish durable telemetry or trace export from the separate scheduled observer.

If Aspire's local OTLP endpoint uses a development certificate whose host name does not match its LAN address, `HERD_OTLP_CERT_PATH` can be set to a PEM certificate file. Herd then pins the exact SHA-256 certificate hash for its OTLP connection instead of accepting arbitrary certificates. Use this only with an independently trusted certificate and protect the file from unauthorized replacement; leave it unset for standard TLS verification.

The collector adds deterministic capacity warnings at 80% disk use and 75% inode use, and critical alerts at 90% for either resource. The daily run writes alerts to the systemd journal and the private report; it does not send external notifications. Unavailable mounts do not produce fabricated capacity values.

DevUI conversations provide conversational context; restarting the development service can discard conversation state. The separate observed network map persists across restarts, while general shared agent memory and durable workflow state remain unimplemented. See [Agent Framework storage](https://learn.microsoft.com/en-us/agent-framework/concepts/agents/conversations/storage) and [observability](https://learn.microsoft.com/en-us/agent-framework/agents/observability).
