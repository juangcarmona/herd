# Rust node observer experiment

This Linux executable is a source experiment for a read-only NodeHome gateway.
It samples its own host load and memory from bounded `/proc` reads and can make
one polled read through outbound, mutually authenticated HTTPS calls to Herd.
The host/container/systemd status input is a protected local projection file;
this experiment has no producer for that file and does not query Docker or
systemd directly. Missing, stale, or invalid projection evidence is reported as
unknown. This is not a real NodeHome installation or deployment.

## Commands

Use Rust/Cargo 1.91.1. From the repository root, `--once` prints one local host
sample:

```sh
run/prototypes/node-observer/target/release/herd-node-observer --once
```

The one-shot gateway client accepts an absolute protected configuration path:

```sh
run/prototypes/node-observer/target/release/herd-node-observer \
  --connect-once --config /etc/herd/node-observer.json
```

For ongoing node resource observations, `--connect` runs a persistent poller:

```sh
run/prototypes/node-observer/target/release/herd-node-observer \
  --connect --config /etc/herd/node-observer.json
```

It polls every 500 ms while healthy and applies an error backoff capped at 30
seconds. Idle polls produce no repeated output; only state or error transitions
are logged. Configuration and node policy are reloaded each cycle and checked
again before result delivery. The poll TLS agent is reused while the endpoint,
client certificate, key, and trust files remain byte-for-byte unchanged; those
protected files are still re-read each cycle. Result delivery builds a fresh TLS
agent with the remaining request deadline. Replay reservations and the two-second
per-request budget remain in force. `--connect-once` remains available for a
single poll/result exchange.

The configuration shape is:

```json
{
  "node": "node-home",
  "endpoint": "https://gateway.example:7443",
  "certificateFile": "/etc/herd/node-client.pem",
  "privateKeyFile": "/etc/herd/node-client-key.pem",
  "trustCertificateFile": "/etc/herd/gateway-ca.pem",
  "policyFile": "/etc/herd/node-observer-policy.json",
  "projectionFile": "/var/lib/herd/node-runtime-projection.json",
  "replayFile": "/var/lib/herd/node-observer-replay.json"
}
```

All paths must be absolute and protected from other-user modification; private
keys and replay state require owner-only access. The endpoint must be HTTPS with
an authority only. Policy contains exact local grants and the allowed runtime
instance IDs, for example `{"grants":[{"originAgent":"suricata","capability":"node.inventory.read","node":"node-home","resource":"inventory"}],"runtimeInstances":["suricata-main"]}`.
The policy is reloaded around sampling and result submission so revoked access
fails closed. The client uses explicit CA roots, validates the server name and
chain, presents the node certificate, disables redirects and proxies, and applies
bounded request, response, and time limits.

The optional local projection has shape
`{"node":"node-home","runtimes":[...]}` using the node gateway runtime
observation fields. Only selected instance IDs are returned. Entries must be
fresh and valid; otherwise the selected instance is represented with unknown
state and unknown evidence, without sampling another source.

## Verification and limits

Run `./run/check_node_observer.sh` from the repository root with Rust/Cargo
1.91.1 to execute locked crate tests and a release build. Host measurements are
local observations, not remote execution or general machine inventory. The
projection is an input boundary only: Rust has no Docker socket or shell
command capability. A separately trusted fixed producer and isolated user
services support the [bounded Node Home pilot](../../../docs/operations/node-home-pilot.md);
ongoing operation and fleet rollout remain unqualified.
