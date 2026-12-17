# Ask Herd about machine resources

Open Suricata on the trusted LAN/VPN at <http://192.168.0.3:17641/> and ask in
Spanish, for example: "¿Cómo van la CPU, la RAM y el disco de cada nodo?" The normal pack
workspace can consult Suricata through its existing independent collaboration
grants. An answer must name each requested node and distinguish fresh evidence,
missing enrollment, denied scope and unavailable connectivity.

`ReadNodeInventory(node)` fixes the capability/resource to
`node.inventory.read / inventory`. Each node requires its own certificate,
central exact grant and independent node-local exact grant. The tool cannot name
commands, paths or arbitrary URLs. Host-only nodes can return no runtime entries;
that does not mean they have no services. Selected containers still report only
running state, not application readiness.

## Resident node deployment

`deployments/systemd/node-runtime/` replaces the short pilot's observer/expiry
timers with a resident unprivileged user service. Keep protected files under
`~/.herd-node-runtime/`, separate `credentials`, `policy`, `projection`, `state`
and `bin` directories; migrate durable replay state while the old client is
stopped. The optional fixed producer refreshes selected container and systemd
runtime projections. Its existing Docker allowlist remains the five Node Home
containers. The systemd allowlist is limited to `herd-control-plane.service` and
`bastion-ai-qwen4-ninfer.service`, identified as `herd/herd-control-plane` and
`local-ai-inference/qwen4-inference` respectively. A protected selection uses
`runtimeKind: "systemd"` with the exact unit name; manager scope comes from the
fixed unit metadata, never from selection input. Herd is queried through the
system manager. Inference is queried through the producer's own user manager,
using `/run/user/<producer-uid>` and its `bus`; the producer and user manager
must run as the same user. The producer supplies a fixed environment rather than
inheriting one. It reads only the unit ID and active state, with a two-second
command timeout. A missing or inaccessible manager, command failure, unsupported
transitional state, or malformed, duplicate, extra, missing or ambiguous output
becomes unknown. A successful `ActiveState=failed` is reported as failed.
Legacy container selection entries remain accepted, and new container entries
may set `runtimeKind: "container"` explicitly.

This systemd producer path is fixture-tested source behavior only. The existing
qualification table below records earlier deployed observations; it does not
claim either systemd unit was sampled or selected on Bastion. Real producer
privileges, installed selection/configuration and operational qualification remain
separate work. Host-only nodes need no Docker authority or producer.

The Rust process reuses the poll TLS client, checks protected input bytes and
policy again each cycle, sleeps between idle polls and uses capped failure
backoff. Certificate/key changes require a reviewed restart if the filesystem
sandbox cannot read an atomically replaced credential. Certificate expiry denies
reads; the existing short-lived pilot CA is not an automatic renewal service.

Node-read receipts retain no sample. A separate fingerprint/deadline journal
releases only expired matching node reservations. Live and legacy operation
receipts are preserved; mismatched crash remnants stay fail-closed. The 8,192
receipt ceiling and per-run budgets still apply.

Run `systemctl --user enable --now herd-node-observer.service` after artifact,
policy and certificate verification. Only Node Home needs the projection timer.
User-manager linger must be independently enabled for unattended reboot
continuity. Node Home currently refuses the operator's noninteractive linger
request; running service qualification does not prove reboot continuity.

## VPN enrollment

Bastion is LAN-only; Node Home has WireGuard `10.10.0.20`. Optional relay units bind
only `10.10.0.20:17443` and forward encrypted TCP to `192.168.0.3:17443`, with no TLS
termination or general LAN routing. Include both endpoint IPs in the server SAN.
Do not publish this port through the public reverse proxy. Agent runtime never
uses SSH; trusted operators use their verified SSH access for installation only.

The owner authorized bootstrap access to Edge Hub and Almorox. A reachable SSH
handshake alone is not successful enrollment. Keep each node explicitly unavailable
until its own certificate and real reads are verified. See the qualification
record below for the remaining Edge Hub kernel prerequisite.

## Verification and recovery

Run the full source gate, focused node/retention tests and the model-to-Rust fake
inference integration before promotion. Preserve the prior image, private
config/catalog and a consistent whole control-state backup. Source promotion
must first check that no agent execution is active. Restart Herd only, preserving
inference and Node Home application containers. Then make a bounded real model
query through the same HTTP surface used by the browser and inspect the actual
source decisions, requested nodes and answer.

To recover, stop the new observer/producer/relay units, preserve their replay and
private state, then restore the prior Herd source/config/catalog/drop-in. The
retention journal is separate so old gateways keep their receipt format; do not
erase receipts or reopen uncertain operations during recovery.


## Qualification observed on 2026-12-17

Runtime source `94362d54760517ba437921cf55149d8523c0bea9` is deployed to Bastion
and Node Home, with the same hash-verified Rust client and wrappers installed on
Almorox. Each has a separate locally generated private key, enrolled certificate,
exact central grant and independent node policy. Private artifact hashes,
configuration backups and request evidence remain outside Git.

| Node | Live result | Selected runtimes | Remaining qualification |
| --- | --- | --- | --- |
| Bastion | Resident client; fresh host CPU, memory and root capacity returned | None; host-only | Renewal and restart/reboot/soak lifecycle |
| Node Home | Resident client; fresh host resources and five running container states returned | DomusMind, Home Assistant, MQTT, Zigbee2MQTT, Unbound | User linger, dedicated projection producer identity and lifecycle |
| Node Almorox | Resident client; fresh host resources returned through the encrypted VPN relay | None; host-only | User linger and lifecycle |
| Edge Hub | SSH identity/access verified; observer not installed or enrolled | None | Kernel prerequisite: running Debian 12 kernel 6.1 exposes Landlock ABI 2; this sandbox requires ABI 6 |

A real Suricata HTTP chat query completed in 8.6 seconds and returned fresh
observations from the three enrolled machines, explicitly denying the missing
Edge Hub enrollment. An earlier real Owl conversation consulted Suricata and
returned the then-enrolled Bastion and Node Home results. The three-node query
does not establish a four-node result or a later Owl consultation. These bounded
checks used existing local inference; its service was not restarted.

The full local source gate passed at the runtime revision: 15 Rust unit tests,
two CLI tests, locked release build, existing .NET compatibility suites, gateway
receipt-retention checks, 56 collector tests and 239 other Python tests. Nine
model-tool/gateway/Rust integration tests and systemd unit verification passed.
Independent Luna review of `38be677..94362d5` found no remaining blocker.
[Hosted verification at the runtime revision](https://github.com/juangcarmona/herd/actions/runs/50119310846)
completed successfully. These checks do not prove certificate renewal or reboot
continuity.

All three observer processes are unprivileged user services. Bastion already has
user linger; Node Home and Almorox reported `Linger=no`. Their current successful
reads do not prove startup without a login after reboot. Enabling linger requires
the owner's administrative action. Certificates still depend on the short-lived
pilot CA and require renewal before expiry; automatic renewal is not implemented.
Edge Hub offers a 6.12 backports kernel, but installing it and rebooting the VPN
hub require a separate operator decision. No older-kernel sandbox exception was
introduced.
