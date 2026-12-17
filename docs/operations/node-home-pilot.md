# Supervised Node Home read-only pilot

Owner authorization: deploy and test Node Home, read-only host resources and
selected runtime state. No model invocation, repair or Home Assistant API access
is required. Source remains the reviewed feature revision until separately merged.

## Boundary and inputs

The native unprivileged Rust client reads fixed `/proc` resources and host `/`
capacity. It only receives typed inventory requests through outbound mutual TLS.
A separate trusted operator producer has the operator's existing Docker authority
and inspects only `domusmind`, `homeassistant`, `mqtt`, `zigbee2mqtt`, `unbound`.
The fixed Docker format returns ID/status only. It accepts no request from agents.
The Rust client cannot open Unix sockets, Docker or operator files; Landlock and
seccomp enforce that boundary. TCP is limited to the configured port; TLS checks
server identity. The projection preserves original timestamps and expires in 30s.
An `active` container means running, not application health or readiness.

Private files live under `~/.config/herd-node-pilot/` on Node Home and
`~/.config/herd/node-home-pilot/` on Bastion, outside Git. Every directory is 0700;
JSON, certificates, keys and observations are 0600. Use separate `credentials/`,
`policy/`, `projection/` and `state/` subdirectories. The writable replay directory
must never contain a policy, projection, config, credential or executable; the
launcher rejects such overlap. The node key is generated on
Node Home. A seven-day pilot CA on Bastion signs server/client certificates;
there is no automatic renewal. Central enrollment pins the node certificate
fingerprint. Central and node-local exact grants are independently required.
The Suricata declaration includes `node-home` and `node.inventory.read`; its
independent grant is exactly `node.inventory.read / node-home / inventory`.

## Package and activate

1. Run `./run/check.sh` with the pinned Rust toolchain, independently review the
   exact revision, and build a unique image with `HERD_BUILD_IMAGE=... ./run/build_containers.sh`.
   Record the source, image ID and ControlPlane/Rust/launcher SHA-256 hashes.
2. Save the effective systemd environment, config and SQLite catalog using the
   SQLite backup API. Preserve all control state and agent volumes. Prepare a
   private candidate config/catalog copy, retaining every other grant/definition.
   Add only the listener, enrollment and Suricata declaration/grant above.
3. Install reviewed Rust binary and Python launchers under Node Home's private
   `bin/`, private credentials/policy/producer configuration, and the six units
   in `deployments/systemd/node-pilot/`. Do not enable them at boot or change linger.
4. Check for active assessments, stop only Herd Aspire, snapshot the complete
   private control directory, and add one last-sorting drop-in pointing to the
   exact candidate AppHost, private config/catalog and unique image. Preserve the
   existing launch profile and environment. Restart only Herd; never inference.
5. Check every existing agent health endpoint before starting the expiry timer,
   then projection/observer timers. The client runs every 500ms; evidence refreshes
   every five seconds. The expiry timer stops both after thirty minutes. Restart
   expiry explicitly for each separately supervised window; never enable boot timers.

## Live proof and stop conditions

Use `docker exec --user 62001:1003 herd-suricata python3 ...` to make the bounded
Unix API sequence `POST /runs`, `POST /capabilities`, then always close the run.
Use empty arguments, exact scope and fresh idempotency/correlation IDs. Kernel
peer credentials identify Suricata; do not inject an origin identity. This uses
no inference credits and does create ordinary run/audit/receipt records.

Inspect receipt capacity before admission; allow at most ten manual reads in
this window and stop if capacity is near 8,192. Idle polls create no receipts.
Verify actual resources, five selected states and timestamps, independent local
denial/recovery, certificate enrollment revocation/recovery, and existing agent
and Node Home container health. Keep raw samples private. Stop the pilot on any
regression, stale/unknown unexpected evidence, repeated failure or resource spike.
User-manager linger is disabled on Node Home: reboot continuity is not qualified.
Ongoing daemon operation, CA renewal and receipt rotation remain separate work.

## Recovery

Stop the two node timers/services first. Stop Herd Aspire; preserve control state,
receipts and all agent volumes. Remove only the new pilot drop-in, reload systemd
and start the prior source/image/config/catalog recorded in the backup. If a
catalog/control-state restoration is needed, use its matching whole snapshot and
binary; do not delete SQLite or receipts. Recheck all agent health endpoints.
No recovery step restarts inference or Node Home applications.
