# Development, deployment and operational runbook

## Current active deployment

Bastion runs the new Aspire container application. Use the [container runbook](aspire-containers.md) for the installed service. The dedicated-account instructions below describe an alternative host-only deployment, not installed services.

## Local qualification

Run `npm ci --ignore-scripts --no-audit --no-fund`, then `./run/check.sh` from the
repository root. The test suite uses fake inference and ephemeral private endpoints;
no GPU call or infrastructure mutation occurs. `python3 run/smoke_real.py` is the
separate explicit real-model test, bounded to two requests/512 output tokens each.
The profile is the actual existing Qwen4 endpoint, not a downloaded model.

Use `run/local_profile.py` and the foreground commands in the README for a single
identity development session. Each development gateway maps the current UID to
one agent, and must have its own private state/socket directory. Never use these
fixtures to claim four independent production identities. Shut down temporary
processes when finished; tests own and remove their temporary directories.

## Prepare a package

These commands build local files only:

```bash
dotnet publish src/Herd.AgentHost -c Release -o .state/package/agent --nologo
dotnet publish src/Herd.ControlPlane -c Release -o .state/package/control --nologo
dotnet publish src/Herd.EdgeRuntime -c Release -o .state/package/edge --nologo
```

Run `python3 run/verify_package.py` after publishing to assemble and qualify the local package with fake inference. It checks the published isolated AgentHost, gateway and collector tool round trip without reading application source at runtime.

Package `agents/`, the Python runtime collectors, `run/isolate_agent.py` and the
reviewed systemd artifacts alongside the published applications. Do not copy
operator configuration, source worktree launch settings, observations, keys,
`bin`/`obj`, logs or any model artifact. Local package existence is not deployment.

## Alternative host-only installation — not installed

Review `deployments/systemd/sysusers.conf`, install dedicated users with no login,
verify `id` shows no sudo/docker/administrative membership, and determine each
actual UID. Replace placeholder UIDs in a private runtime configuration. All four
agent UIDs must differ from each other and the gateway's UID. Agents never own
policy/manifests or adapter credentials.

Provision root-owned read-only files under `/opt/herd` and `/etc/herd`; gateway
configuration can be `root:herd-control` mode 0640. The control unit retains only
its private configuration group and the gateway socket group. Agent binaries live
in `/opt/herd/agent`; do not grant the launcher read access to all of `/opt/herd`.
The socket directory is `/run/herd`, group `herd-agents`, mode 0750; socket mode
0660. Broker state is `/var/lib/herd-control-plane` mode 0700, each agent has its
own `/var/lib/herd-<name>` mode 0700. No inference credential is currently needed;
future credentials belong only in the broker's protected environment file.

The initial control-unit template permits loopback network access only and hides
private devices. GPU/Docker observations can correctly become unknown under this
minimal profile. Do not grant the full Docker socket or loosen restrictions just
to make a health check green. Review a narrowly scoped deterministic observer or
adapter before adding device/service access. Provide an approved sanitized map
copy for Hawk/Shepherd; never copy administrative HA/SSH credentials into agents.

Render manifest schedules without starting services using the published control
executable: `HERD_RUNTIME_CONFIG=/etc/herd/runtime.json dotnet /opt/herd/control/Herd.ControlPlane.dll --render-timers /tmp/herd-timers`.
Review/install the resulting per-agent timer drop-ins; this makes each manifest's
`scheduleSeconds` effective rather than silently relying on the five-minute default.
The rendering command does not acquire runtime state or require inference.

After installing files, run `systemd-analyze verify` against the units, verify
actual account IDs, file ownership, group membership and installed cgroups/network
policy, then obtain operator approval before starting/enabling anything. Suggested
post-approval commands are `systemctl start herd-control-plane.service` and
`systemctl start herd@suricata.service`. Enable individual `herd@<agent>.timer`
only after that agent's acceptance. These commands were **not** executed here.
Stop one agent independently with `systemctl stop herd@hawk.timer herd@hawk.service`.
The original DevUI was retired by the later authorized container cutover. The inference service remains unchanged.

## Health and troubleshooting

Authenticated callers can query `/health/live` and `/health/ready` over the Unix
socket. Live means the gateway process is available. Ready distinguishes loaded
policy, configured/unprobed inference, an open failure circuit, persisted
quarantine, and node heartbeat health. It does not claim an unprobed model is
ready. `/agent` with `--validate` verifies a principal/manifest without inference.
Capability results distinguish unavailable sources, policy denial, invalid input,
budget exhaustion, preconditions, execution failure and successful execution.

- 403: unknown kernel UID, wrong principal kind or unsupported operation. Changing
  an agent-name header cannot fix identity; inspect actual UID and independent grant.
- 400: duplicate/unknown fields, invalid profile/manifest/arguments or malformed IDs.
- 429: HTTP rate, occupied run, inference admission, retry/circuit or budget limits.
  Inspect bounded metadata and avoid retry loops; a new event does not remove limits.
- Unknown GPU/containers/services: inspect deterministic source errors and account
  permissions. Missing probes are not healthy observations.
- Unknown HA/network map: provision `observationFile` or review existing observer
  coverage. Cache reads do not refresh liveness timestamps or run remote collectors.
- `inference: quarantined`: preserve state, verify the upstream request is quiescent
  independently, then stop the gateway and deliberately clear its private quarantine
  marker. Restarting alone retains quarantine. Do not clear it automatically.
- Replay store full: stop admission and archive receipts under operator control;
  assess the deduplication horizon before rotation. No automatic action retry.
- Edge offline: local observations continue; one spool item is retained and obsolete
  data replaced after one hour. Reconnect re-registers and delivers content-bound
  batches. No model or remote repair is required for basic infrastructure function.

Set standard `OTEL_EXPORTER_OTLP_ENDPOINT`/protocol and trust-root configuration to
an approved collector. Run IDs and capability decision metadata carry correlation.
Raw prompts, credentials, collector payloads and camera images are not audited.
Failure of the telemetry backend does not make inference or observers mandatory
for gateway liveness. Audit rotates at 8 MiB retaining one previous segment;
protect/archive audit records according to the operator's retention needs.

## Distributed follow-up

Only the local process contract is qualified. Before installing edges on Node
Home, Node Almorox or EdgeHub: verify the host and available deterministic adapters,
review resource limits and local policy, approve modifications, and qualify HTTPS
with certificate-to-node mapping/mutual TLS. Do not expose the local UID model as
a TCP identity protocol. Node registration is not permission to issue arbitrary
remote commands. HA on Almorox and EdgeHub management remain unverified.
