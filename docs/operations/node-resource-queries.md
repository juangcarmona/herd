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
stopped. The optional fixed producer refreshes the selected Node Home container
projection. Host-only nodes need no Docker authority or producer.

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

Edge Hub and Almorox require their owner's SSH authorization before installation.
A reachable SSH handshake is not permission or successful enrollment. Keep them
explicitly unavailable/unconfigured until their own certificates and real reads
are verified.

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
