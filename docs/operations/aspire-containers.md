# Active Aspire container deployment

## Identity and endpoints

The installed `bastion-aspire-lan.service` runs the AppHost in
`/srv/repos/juangcarmona/herd/src/AppHost`. Aspire at
`https://192.168.0.3:18888/` owns `gateway` and four container resources:

| Resource | UID:GID | Private LAN page | State volume |
|---|---|---|---|
| suricata | 62001:1003 | http://192.168.0.3:17641/ | herd-suricata-state |
| hawk | 62002:1003 | http://192.168.0.3:17642/ | herd-hawk-state |
| spider | 62003:1003 | http://192.168.0.3:17643/ | herd-spider-state |
| shepherd | 62004:1003 | http://192.168.0.3:17644/ | herd-shepherd-state |

Access requires the home LAN/VPN. The browser's localhost is not Bastion. Retrieve
the private dashboard login link in your own SSH terminal; do not paste it into
issues or logs shared with others:

```bash
journalctl --user -u bastion-aspire-lan.service -b --no-pager -o cat | grep 'Dashboard:' | tail -1
```

The dashboard uses the local development certificate. Agent pages currently trust
LAN clients and do not implement per-user login. They are not Internet endpoints.

## Build and verify

```bash
./run/build_containers.sh
python3 run/verify_containers.py
./run/check.sh
```

The image is `herd-agent:local`; its .NET base is pinned by digest in the Dockerfile.
The build context includes published agent files and launchers only. The gateway
package lives in `.state/package/control-plane`. `verify_containers.py` creates
four temporary Docker containers/volumes and a fake upstream, then removes only
those owned test resources. It consumes no GPU inference. Do not delete the four
active named state volumes when rebuilding.

Private operator config is `~/.config/herd/runtime-new/runtime.json`, mode 0600.
It uses the example's four distinct UIDs plus the operator UID as kind `operator`
with no grants, solely for health checks. Agents/manifests/collectors point into
this repository; observations point at the existing private map. Socket directory
`~/.local/state/herd-runtime/run` has owner `juan`, group 1003, mode 2750; the
socket inherits group 1003 and mode 0660. Broker state is a separate mode-0700
control directory. Do not mount that directory, private config, SSH keys, Docker
socket or full host filesystem into agents.

Ignored `src/AppHost/Properties/launchSettings.json` profile `lan` supplies
`ASPIRE_LAN_HOST`, `HERD_RUNTIME_CONFIG` and optionally `HERD_AGENT_IMAGE`. It
contains no model credential. The installed systemd drop-in `zz-herd-runtime.conf`
sets the new working directory and clears obsolete compatibility inputs. It uses
`KillMode=mixed` and `KillSignal=SIGINT` so the CLI can gracefully remove session
containers before DCP exits; a default group-wide SIGTERM can leave orphan containers.
The repository includes a reviewed example under `deployments/systemd/aspire/`. The
Aspire CLI installation remains external infrastructure, not a source dependency.

After a successful build, restart only Herd when ready:

```bash
systemctl --user restart bastion-aspire-lan.service
```

Check four agent `/health/ready` endpoints and the five Aspire application
resources. Each health probe verifies connectivity to the authenticated gateway;
it does not by itself prove a fresh model response or fresh remote observation.
The old port 17632 must not serve the former DevUI. No model-service restart is
required. Agent execution uses a 120-second deadline, 1,000 output tokens per
model call, at most four iterations and twelve runs per hour; one shared broker
admits one inference request at a time.

## Scheduling and provenance

`herd-network-watch.timer` keeps the existing five-minute deterministic collection
frequency, now using this repository's collector. Existing remote SSH observers
are retained; no new remote runtime was installed. Hawk/Shepherd receive sanitized
cached map/HA projections. Discovery execution is not granted by default.

`bastion-sentinel.timer` retains its existing daily 08:00 UTC schedule. Its service
now runs `run/scheduled_assessment.py`, which asks Suricata through the bounded
agent API. The private report is `~/.local/state/herd-runtime/assessments/suricata-latest.json`.
This replaces the former three direct-inference daily tasks with one infrastructure
assessment; CI work preparation is not migrated into an unrestricted agent tool.
Other agents currently run on demand. Manifest schedules are not implicitly active.

## Recovery

The cutover backup is private under `~/.config/herd/runtime-new/cutover-backup-*`.
It retains the prior Aspire unit/drop-ins; original source remains intact. To
recover, stop the new Aspire service, preserve all state volumes and broker
receipts, then restore the verified prior drop-ins or remove only the newly added
`zz-herd-runtime.conf`, observer `herd-repository.conf` and sentinel
`herd-runtime.conf`. Reload systemd and start the chosen application. Do not run
both applications as the normal environment. No rollback changes inference.

Gateway startup acquires its exclusive state lock, then removes only a socket
owned by the current UID after confirming it has no listener. Active sockets,
symlinks and ordinary files are never replaced. Crash recovery and normal-file
preservation have real-process tests.

On an ambiguous upstream disconnect/cancellation the broker persists quarantine;
verify that actual model work is quiescent before an operator clears it. Container
restart alone intentionally does not erase the broker's safety state. Run closure
and deadlines remain authoritative if a client disconnects.
